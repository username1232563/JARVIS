# JARVIS AI model pack

This folder contains the reproducible Ollama model definition and Windows installer script for the first JARVIS-specific local model.

## Build from the app

1. Start Ollama.
2. Install or select a base model in **AI-modeller**.
3. Click **Bygg JARVIS AI**.
4. JARVIS creates **jarvis-assistant:latest**, selects it, and routes future local chat and agent planning through it.

The builder uses Ollama's local model creation endpoint and reuses the selected base model's weights. The first build can take several minutes. The resulting model is a custom JARVIS model profile with its own system instructions and examples; it is **not** a newly pretrained or LoRA-fine-tuned foundation model. The base model remains required on disk because Ollama shares its layers locally.

## Build manually on Windows

Open PowerShell in the repository root:

    .\models\jarvis\install.ps1

Choose another already-published Ollama base model if needed:

    .\models\jarvis\install.ps1 -BaseModel "your-model:tag"

The script downloads the base model through Ollama if it is not already installed, then creates **jarvis-assistant**.

## Download and distribution

The small model definition and setup script are included in this repository. Model weights are not committed to GitHub: they are multi-gigabyte files and remain subject to the base model's license. A future release can publish a separately packaged adapter after a real fine-tuning run and license review.
