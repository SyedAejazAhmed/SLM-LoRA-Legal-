"""AdaptiveLoRA-Legal utilities for Qwen, Phi2, and Gemma.

This module centralizes:
1) Dataset-size-aware hyperparameter bootstrapping.
2) Online adaptation from eval-loss trends.
3) Dataset ingestion helpers for CPT and SFT from this repository.
4) Continual-learning metrics and merged-model artifact checks.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Literal, Optional, Sequence, Tuple

ModelName = Literal["qwen", "phi", "gemma"]


@dataclass
class AdaptiveConfig:
    model_name: ModelName
    learning_rate: float
    num_epochs: int
    warmup_steps: int
    eval_steps: int
    save_steps: int
    max_grad_norm: float
    weight_decay: float
    early_stopping_patience: int
    early_stopping_threshold: float
    eval_batch_size: int
    dtype: str
    replay_ratio: float


def _base_bootstrap(train_size: int) -> Dict[str, float]:
    if train_size <= 1500:
        return {
            "learning_rate": 5e-5,
            "num_epochs": 6,
            "warmup_steps": 50,
            "eval_steps": 100,
            "save_steps": 100,
            "max_grad_norm": 0.7,
            "weight_decay": 0.01,
            "early_stopping_patience": 2,
            "early_stopping_threshold": 0.001,
            "eval_batch_size": 8,
        }
    if train_size <= 8000:
        return {
            "learning_rate": 8e-5,
            "num_epochs": 4,
            "warmup_steps": 100,
            "eval_steps": 100,
            "save_steps": 100,
            "max_grad_norm": 0.8,
            "weight_decay": 0.01,
            "early_stopping_patience": 3,
            "early_stopping_threshold": 0.001,
            "eval_batch_size": 8,
        }
    return {
        "learning_rate": 1e-4,
        "num_epochs": 3,
        "warmup_steps": 200,
        "eval_steps": 200,
        "save_steps": 200,
        "max_grad_norm": 1.0,
        "weight_decay": 0.01,
        "early_stopping_patience": 3,
        "early_stopping_threshold": 0.001,
        "eval_batch_size": 8,
    }


def bootstrap_config(
    train_size: int,
    model_name: ModelName = "qwen",
    replay_ratio: float = 0.1,
) -> AdaptiveConfig:
    """Pick conservative starting values by train size with minor model-specific tweaks."""
    cfg = _base_bootstrap(train_size)
    dtype = "bf16"

    if model_name == "phi":
        # Phi2 is typically more sensitive on small datasets.
        cfg["learning_rate"] = min(cfg["learning_rate"], 4e-5)
        cfg["eval_batch_size"] = 6
        dtype = "fp16"
    elif model_name == "gemma":
        cfg["learning_rate"] = min(cfg["learning_rate"], 5e-5)
        cfg["num_epochs"] = min(int(cfg["num_epochs"]), 5)
        cfg["eval_batch_size"] = 6
        dtype = "bf16"

    return AdaptiveConfig(
        model_name=model_name,
        learning_rate=float(cfg["learning_rate"]),
        num_epochs=int(cfg["num_epochs"]),
        warmup_steps=int(cfg["warmup_steps"]),
        eval_steps=int(cfg["eval_steps"]),
        save_steps=int(cfg["save_steps"]),
        max_grad_norm=float(cfg["max_grad_norm"]),
        weight_decay=float(cfg["weight_decay"]),
        early_stopping_patience=int(cfg["early_stopping_patience"]),
        early_stopping_threshold=float(cfg["early_stopping_threshold"]),
        eval_batch_size=int(cfg["eval_batch_size"]),
        dtype=dtype,
        replay_ratio=float(max(0.0, min(1.0, replay_ratio))),
    )


def adapt_from_eval_curve(cfg: AdaptiveConfig, eval_losses: Sequence[float]) -> Dict[str, float]:
    """Adapt learning knobs using validation trend.

    Policy:
    - If eval worsens for 2 consecutive checkpoints: reduce LR by 50%, increase replay,
      and recommend stopping current stage.
    - If eval improves very slowly (delta < threshold): reduce LR by 20%.
    - Else keep settings unchanged.
    """
    if len(eval_losses) < 3:
        return {
            "learning_rate": cfg.learning_rate,
            "should_stop": False,
            "replay_ratio": cfg.replay_ratio,
            "trigger_replay_augmentation": False,
        }

    last3 = [float(x) for x in eval_losses[-3:]]
    worsened_twice = (last3[2] > last3[1]) and (last3[1] > last3[0])
    latest_delta = abs(last3[2] - last3[1])

    if worsened_twice:
        return {
            "learning_rate": max(cfg.learning_rate * 0.5, 1e-6),
            "should_stop": True,
            "replay_ratio": min(cfg.replay_ratio + 0.05, 0.3),
            "trigger_replay_augmentation": True,
        }

    if latest_delta < cfg.early_stopping_threshold:
        return {
            "learning_rate": max(cfg.learning_rate * 0.8, 1e-6),
            "should_stop": False,
            "replay_ratio": cfg.replay_ratio,
            "trigger_replay_augmentation": False,
        }

    return {
        "learning_rate": cfg.learning_rate,
        "should_stop": False,
        "replay_ratio": cfg.replay_ratio,
        "trigger_replay_augmentation": False,
    }


def _clean_legal_text(text: Optional[str]) -> str:
    if not text:
        return ""
    cleaned = text
    # Remove common OCR/boilerplate noise from source files.
    cleaned = re.sub(r"THE GAZETTE OF INDIA EXTRAORDINARY", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"PRISM AI\s*-\s*CHAT[^\n]*", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\[REDACTED\]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def _iter_report_files(reports_dir: Path) -> Iterable[Path]:
    if not reports_dir.exists():
        return []
    return sorted(p for p in reports_dir.glob("*.json") if p.is_file())


def load_cpt_corpus_texts(dataset_root: str) -> List[str]:
    """Load cleaned CPT corpus from processed statutes and court report texts."""
    root = Path(dataset_root)
    processed_dir = root / "processed"
    reports_dir = root / "Reports" / "json"
    texts: List[str] = []

    for fp in sorted(processed_dir.glob("*.json")):
        data = json.loads(fp.read_text(encoding="utf-8"))
        chapters = data.get("chapters", [])
        for ch in chapters:
            for sec in ch.get("sections", []):
                content = _clean_legal_text(sec.get("content", ""))
                if content:
                    texts.append(content)

    for fp in _iter_report_files(reports_dir):
        data = json.loads(fp.read_text(encoding="utf-8"))
        for case in data.get("cases", []):
            raw_text = _clean_legal_text(case.get("raw_text", ""))
            if raw_text:
                texts.append(raw_text)
            case_content = case.get("case_content", {})
            for key in (
                "facts",
                "issues",
                "procedure",
                "evidence",
                "decision",
                "final_outcome",
            ):
                chunk = _clean_legal_text(case_content.get(key))
                if chunk:
                    texts.append(chunk)

    return texts


def load_sft_pairs(dataset_root: str) -> List[Dict[str, str]]:
    """Load SFT prompt/response pairs from instruction and report QA files."""
    root = Path(dataset_root)
    instruction_dir = root / "instruction"
    reports_dir = root / "Reports" / "json"
    pairs: List[Dict[str, str]] = []

    for fp in sorted(instruction_dir.glob("*_instruction_dataset.json")):
        data = json.loads(fp.read_text(encoding="utf-8"))
        for act_name, chapters in data.items():
            for chapter in chapters.values():
                sections = chapter.get("sections", {})
                for sec_obj in sections.values():
                    for qa in sec_obj.get("qa", []):
                        query = _clean_legal_text(qa.get("query", ""))
                        response_bits = [
                            qa.get("answer", ""),
                            qa.get("explanation", ""),
                            qa.get("description", ""),
                        ]
                        response = _clean_legal_text("\n".join(x for x in response_bits if x))
                        if query and response:
                            pairs.append(
                                {
                                    "source": "instruction",
                                    "act": act_name,
                                    "prompt": query,
                                    "response": response,
                                }
                            )

    for fp in _iter_report_files(reports_dir):
        data = json.loads(fp.read_text(encoding="utf-8"))
        court = data.get("court", "unknown")
        for case in data.get("cases", []):
            for qa in case.get("qa_pairs", []):
                question = _clean_legal_text(qa.get("question", ""))
                answer = _clean_legal_text(qa.get("answer", ""))
                if question and answer:
                    pairs.append(
                        {
                            "source": "report_qa",
                            "court": court,
                            "act": _clean_legal_text(case.get("law_used", "")) or "unknown",
                            "prompt": question,
                            "response": answer,
                        }
                    )

    return pairs


def split_sft_by_court(
    pairs: Sequence[Dict[str, str]],
    holdout_court: str = "Delhi high court",
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    """Split SFT data by held-out court to reduce leakage across legal reports."""
    train: List[Dict[str, str]] = []
    eval_set: List[Dict[str, str]] = []
    target = holdout_court.lower().strip()

    for sample in pairs:
        court = sample.get("court", "").lower().strip()
        if court and court == target:
            eval_set.append(sample)
        else:
            train.append(sample)
    return train, eval_set


def compute_continual_metrics(task_score_matrix: Sequence[Sequence[float]]) -> Dict[str, float]:
    """Compute AP, forgetting rate, forward transfer, backward transfer.

    task_score_matrix[i][j] means score on task i after training up to task j.
    Matrix shape should be T x T with meaningful values on and below diagonal.
    """
    if not task_score_matrix:
        return {"ap": 0.0, "forgetting_rate": 0.0, "fwt": 0.0, "bwt": 0.0}

    t = len(task_score_matrix)
    final_col = t - 1
    ap = sum(task_score_matrix[i][final_col] for i in range(t)) / t

    forget_vals: List[float] = []
    for i in range(t - 1):
        max_before_final = max(task_score_matrix[i][j] for j in range(i, final_col))
        forget_vals.append(max_before_final - task_score_matrix[i][final_col])
    forgetting_rate = sum(forget_vals) / len(forget_vals) if forget_vals else 0.0

    fwt_vals: List[float] = []
    for i in range(1, t):
        fwt_vals.append(task_score_matrix[i][i] - task_score_matrix[i][0])
    fwt = sum(fwt_vals) / len(fwt_vals) if fwt_vals else 0.0

    bwt_vals: List[float] = []
    for i in range(t - 1):
        bwt_vals.append(task_score_matrix[i][final_col] - task_score_matrix[i][i])
    bwt = sum(bwt_vals) / len(bwt_vals) if bwt_vals else 0.0

    return {
        "ap": float(ap),
        "forgetting_rate": float(forgetting_rate),
        "fwt": float(fwt),
        "bwt": float(bwt),
    }


def validate_merged_model_artifacts(merged_dir: str) -> Dict[str, object]:
    """Validate merged model artifacts before deployment.

    Accepts either:
    - model.safetensors
    - model.safetensors.index.json + at least one shard file
    """
    p = Path(merged_dir)
    if not p.exists():
        return {"ok": False, "reason": "merged_dir_not_found"}

    single_file = p / "model.safetensors"
    index_file = p / "model.safetensors.index.json"

    has_single = single_file.exists()
    has_index = index_file.exists()

    shard_count = 0
    if has_index:
        shard_count = len([x for x in p.glob("model-*.safetensors") if x.is_file()])

    ok = has_single or (has_index and shard_count > 0)
    reason = "ok" if ok else "missing_weight_artifacts"
    return {
        "ok": ok,
        "reason": reason,
        "has_model_safetensors": has_single,
        "has_index": has_index,
        "shard_count": shard_count,
    }


def summarize_recommendations(
    train_size: int,
    eval_losses: Sequence[float],
    model_name: ModelName = "qwen",
    replay_ratio: float = 0.1,
) -> Dict[str, object]:
    """One-shot helper for notebooks and scripts."""
    cfg = bootstrap_config(train_size, model_name=model_name, replay_ratio=replay_ratio)
    online = adapt_from_eval_curve(cfg, eval_losses)
    result = asdict(cfg)
    result.update(
        {
            "train_size": train_size,
            "adapted_learning_rate": online["learning_rate"],
            "should_stop": online["should_stop"],
            "adapted_replay_ratio": online["replay_ratio"],
            "trigger_replay_augmentation": online["trigger_replay_augmentation"],
        }
    )
    return result
