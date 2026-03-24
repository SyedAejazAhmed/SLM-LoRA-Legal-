# SLM-LoRA-Legal

Fine-tuning Small Language Models (SLMs) using LoRA adapters for legal document understanding and analysis, with focus on Indian legal acts.

## Project Overview

This project focuses on adapting small language models for legal domain tasks using Low-Rank Adaptation (LoRA). The models are trained on Indian legal datasets including BNS (Bharatiya Nyaya Sanhita), BNSS (Bharatiya Nagarik Suraksha Sanhita), and BSA (Bharatiya Sakshya Adhiniyam).

## Models Supported

- **Gemma-2B** - Google's 2B parameter model
- **Phi2-2.7B** - Microsoft's 2.7B parameter model
- **Qwen2.5-1.5B** - Alibaba's 1.5B parameter model

## Project Structure

```
SLM-LoRA-Legal/
├── dataset/               # Data processing and dataset management
│   ├── instruction/       # Instruction dataset creation
│   ├── processed/         # Processed dataset files
│   ├── Reports/          # High court case reports
│   └── BNS.py, BNSS.py, BSA.py
├── finetune SLM/         # Model fine-tuning notebooks and outputs
│   ├── Gemma-2B/
│   ├── Phi2-2.7B/        # Phi model fine-tuning with trained adapters
│   └── Qwen2.5-1.5B/     # Qwen model fine-tuning with trained adapters
├── main.py               # Main execution script
└── requirements.txt      # Project dependencies
```

## Key Components

### Dataset
- **BNS (Bharatiya Nyaya Sanhita)** - Indian Penal Code equivalent
- **BNSS (Bharatiya Nagarik Suraksha Sanhita)** - Criminal Procedure Code equivalent
- **BSA (Bharatiya Sakshya Adhiniyam)** - Indian Evidence Act equivalent
- **High Court Cases** - Reports from various Indian high courts

### Fine-tuning
Each model directory contains:
- Fine-tuning notebooks for model adaptation
- Trained LoRA adapters in `lora_adapters/`
- Merged models in `{model}-legal-merged/`
- Training histories and evaluation results

## Getting Started

### Installation

```bash
pip install -r requirements.txt
```

### Running the Project

```bash
python main.py
```

## Training

Each model can be fine-tuned using the provided notebooks:

1. Navigate to the model directory (e.g., `finetune SLM/Phi2-2.7B/`)
2. Open the fine-tuning notebook (`phi_finetune.ipynb`)
3. Run the cells to train the model with LoRA adapters
4. Use `merge_adapter.ipynb` to merge adapters with the base model

## Evaluation

Results and metrics are available in the `results/` directory of each model:
- `evaluation_report.json` - Detailed evaluation metrics
- `predictions_log.json` - Model predictions on test data
- Training history and summaries

## Requirements

See `requirements.txt` for all dependencies.

## License

[Add your license information here]

## Contributors

[Add contributor information here]
