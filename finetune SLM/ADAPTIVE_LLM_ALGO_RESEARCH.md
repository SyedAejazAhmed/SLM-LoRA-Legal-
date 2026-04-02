# Adaptive LLM Fine-tuning: Existing Algorithms and Practical Plan

## Goal
Build a simple model-adaptation algorithm that works across environments without heavy retuning.

## Existing algorithms to study

1. LoRA (Low-Rank Adaptation)
- Baseline PEFT method.
- Train only low-rank adapters instead of full model.

2. QLoRA
- LoRA on quantized base models (4-bit) for low-memory training.
- Useful for resource-constrained environments.

3. AdaLoRA
- Dynamically reallocates adapter rank during training.
- Better parameter budget usage than static LoRA rank.

4. DoRA (Weight-Decomposed LoRA)
- Improves adaptation quality by decoupling magnitude and direction updates.
- Often more stable than plain LoRA on some tasks.

5. IA3
- Parameter-efficient scaling vectors instead of full adapters.
- Very lightweight adaptation for multi-task settings.

6. AdapterFusion / Multi-adapter routing
- Reuse domain adapters and fuse/select at inference.
- Good for "any environment" objective when domains shift.

7. Continual-learning regularization (EWC/L2-SP replay variants)
- Helps reduce catastrophic forgetting when sequentially adapting.

## Key references

- LoRA (Hu et al., 2021): https://arxiv.org/abs/2106.09685
- QLoRA (Dettmers et al., 2023): https://arxiv.org/abs/2305.14314
- AdaLoRA (Zhang et al., 2023): https://arxiv.org/abs/2303.10512
- IA3 / T-Few context (Liu et al., 2022): https://arxiv.org/abs/2205.05638
- Hugging Face PEFT docs: https://huggingface.co/docs/peft/index

## Recommended simple algorithm for your project

Use a two-stage policy:

1. Bootstrap policy (dataset-size aware)
- Small datasets: low LR, more frequent eval, stronger early stopping.
- Larger datasets: slightly higher LR, fewer epochs.

2. Online policy (eval-loss aware)
- If eval loss worsens for 2 consecutive checkpoints: cut LR and stop.
- If eval improvement is tiny: decay LR modestly.
- Otherwise continue.

This is implemented in:
- finetune SLM/Qwen2.5-1.5B/adaptive_lora_algorithm.py

## Implemented in code now

- Unified model support for Qwen, Phi2, and Gemma via model-specific bootstrap adjustments.
- CPT corpus loader from:
	- dataset/processed/*.json section content
	- dataset/Reports/json/*.json raw_text and case_content fields
- SFT pair loader from:
	- dataset/instruction/*_instruction_dataset.json query/answer/explanation/description
	- dataset/Reports/json/*.json qa_pairs question/answer
- Court-based SFT split helper to reduce leakage from near-duplicate case narratives.
- Continual learning metrics helper: average performance, forgetting rate, forward transfer, backward transfer.
- Merge artifact validator to ensure merged model is deployable:
	- model.safetensors OR
	- model.safetensors.index.json plus shard files.

## Practical defaults for your current Qwen data size (~909)
- learning_rate: 5e-5
- epochs: 6
- warmup_steps: 50
- eval_steps/save_steps: 100
- max_grad_norm: 0.7
- weight_decay: 0.01
- early_stopping_patience: 2
- early_stopping_threshold: 0.001

## How to use in notebook flow

1. Compute train size.
2. Apply bootstrap config before TrainingArguments.
3. Keep load_best_model_at_end enabled.
4. Watch eval-loss trend and stop early when degradation is consistent.

## Minimal acceptance gates
- Eval loss should not increase across two consecutive eval checkpoints.
- Hallucination should improve over current baseline.
- Citation and law-identification metrics should remain high while reducing overfit.
