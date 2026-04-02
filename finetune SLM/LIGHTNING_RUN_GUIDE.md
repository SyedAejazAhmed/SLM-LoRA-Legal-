# Lightning.ai Run Guide (AdaptiveLoRA-Legal)

This guide runs the updated adaptive flow for all models without executing anything locally.

## 1) Setup In Lightning

1. Create a Lightning Studio with a GPU.
2. Clone this repo and open the workspace root.
3. Create/activate your venv.
4. Install dependencies once:

```bash
pip install -U pip
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
pip install transformers datasets peft accelerate bitsandbytes sentencepiece
pip install rouge-score nltk bert-score evaluate scikit-learn pandas numpy matplotlib seaborn tabulate python-dotenv tqdm
```

5. If needed for notebook cells, replace `!pip install ...` with `%pip install ...` in Jupyter.

## 2) Generate Adaptive Plan From Dataset

Run this before notebooks to get model-specific defaults from your dataset:

```bash
python "finetune SLM/al_legal_runner.py" \
  --repo-root . \
  --holdout-court "Delhi high court" \
  --replay-ratio 0.10 \
  --output "finetune SLM/al_legal_plan.json"
```

Read output:
- `finetune SLM/al_legal_plan.json`

## 3) Run Fine-tuning Notebooks (Order)

Run in this order:
1. `finetune SLM/Qwen2.5-1.5B/Qwen_finetune.ipynb`
2. `finetune SLM/Phi2-2.7B/phi_finetune.ipynb`
3. `finetune SLM/Gemma-2B/Gemma_finetune.ipynb`

Notes:
- All three training setup cells now load shared adaptive policy from:
  - `finetune SLM/Qwen2.5-1.5B/adaptive_lora_algorithm.py`
- They auto-apply model-aware defaults and dynamic stop/LR logic from eval-loss trend.
- Do not force 20 epochs; let adaptive + early stop control training.

## 4) Merge and Validate (Gemma)

Run:
- `finetune SLM/Gemma-2B/merge_adapter.ipynb`

This now:
- merges adapter into base model,
- validates merged artifacts,
- fails fast if model weight files are missing.

## 5) What "Up To Mark" Means (Acceptance Gates)

Target gates per run:
1. Eval loss should not increase for 2 consecutive eval checkpoints.
2. Citation accuracy should stay high (>= 0.80 preferred).
3. Law-ID accuracy should improve toward >= 0.75.
4. Hallucination rate should trend down toward <= 0.45.
5. Merged model must pass artifact validation.

## 6) If Training Still Overfits

1. Lower `replay_ratio` increase trigger threshold by using more replay data (0.10 -> 0.15).
2. Reduce LR by another 20 percent.
3. Reduce epochs by 1.
4. Keep eval/save every 100 steps or 50 for smaller batches.

## 7) Output Files To Track

- `*/training_history.csv`
- `*/training_summary.json`
- `*/results/evaluation_report.json`
- `*/results/final_metrics_table.csv`
- `*/results/complete_report.json`
- `*/merge_validation_report.json` (Gemma merge notebook)

## 8) Final Comparison Table (For Paper)

Build final table with:
- Qwen baseline vs adaptive
- Phi baseline vs adaptive
- Gemma baseline vs adaptive
- Ablations:
  - no adaptive stop,
  - no replay trigger,
  - fixed vs adaptive hyperparams.
