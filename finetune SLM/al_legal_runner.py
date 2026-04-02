"""AdaptiveLoRA-Legal planning runner.

This script builds a practical training plan from repository datasets for:
- Qwen2.5-1.5B
- Phi2-2.7B
- Gemma-2B

It does not launch model training by itself. It prepares clean counts, splits,
and model-specific adaptive defaults that can be copied into notebooks.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Dict, List


def load_adaptive_module(repo_root: Path):
    module_path = repo_root / "finetune SLM" / "Qwen2.5-1.5B" / "adaptive_lora_algorithm.py"
    spec = importlib.util.spec_from_file_location("adaptive_lora_algorithm", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load adaptive module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def build_plan(repo_root: Path, holdout_court: str, replay_ratio: float) -> Dict[str, object]:
    module = load_adaptive_module(repo_root)
    dataset_root = repo_root / "dataset"

    cpt_texts = module.load_cpt_corpus_texts(str(dataset_root))
    sft_pairs = module.load_sft_pairs(str(dataset_root))
    train_pairs, eval_pairs = module.split_sft_by_court(sft_pairs, holdout_court=holdout_court)

    eval_losses_seed = [1.60, 1.50, 1.55]
    configs = {
        "qwen": module.summarize_recommendations(
            train_size=len(train_pairs),
            eval_losses=eval_losses_seed,
            model_name="qwen",
            replay_ratio=replay_ratio,
        ),
        "phi": module.summarize_recommendations(
            train_size=len(train_pairs),
            eval_losses=eval_losses_seed,
            model_name="phi",
            replay_ratio=replay_ratio,
        ),
        "gemma": module.summarize_recommendations(
            train_size=len(train_pairs),
            eval_losses=eval_losses_seed,
            model_name="gemma",
            replay_ratio=replay_ratio,
        ),
    }

    return {
        "dataset": {
            "cpt_text_count": len(cpt_texts),
            "sft_pair_count": len(sft_pairs),
            "train_pair_count": len(train_pairs),
            "eval_pair_count": len(eval_pairs),
            "holdout_court": holdout_court,
        },
        "adaptive_configs": configs,
        "next_steps": [
            "Use CPT texts for continual pre-training with replay mixing.",
            "Use SFT train/eval splits in model notebooks with adaptive configs.",
            "Stop/adjust when eval loss rises for two consecutive checkpoints.",
            "Validate merged artifacts before deployment.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build AdaptiveLoRA-Legal training plan.")
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Path to repository root (default: current directory).",
    )
    parser.add_argument(
        "--holdout-court",
        default="Delhi high court",
        help="Court name to hold out for eval split.",
    )
    parser.add_argument(
        "--replay-ratio",
        type=float,
        default=0.1,
        help="Initial replay mix ratio (0.0 to 1.0).",
    )
    parser.add_argument(
        "--output",
        default="finetune SLM/al_legal_plan.json",
        help="Output JSON path.",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    output_path = (repo_root / args.output).resolve()

    plan = build_plan(
        repo_root=repo_root,
        holdout_court=args.holdout_court,
        replay_ratio=max(0.0, min(1.0, args.replay_ratio)),
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")

    print(f"Plan written: {output_path}")
    print(json.dumps(plan["dataset"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
