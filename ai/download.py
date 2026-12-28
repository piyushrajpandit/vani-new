"""Download only data files for the benchmark. Run from the repository root."""
from huggingface_hub import snapshot_download

for model, revision in [
    ("Qwen3-1.7B", "a972f4304f86a0a705d35b378d7a7675d58063a7"),
    ("gemma-3-4b-it", "316726ca0bd24aa323bfaf86e8a379ee1176d1fe"),
]:
    snapshot_download(
        f"unsloth/{model}-unsloth-bnb-4bit",
        revision=revision,
        allow_patterns=["*.json", "*.safetensors", "*.jinja", "*.model", "merges.txt"],
        local_dir=f".runtime/{model}",
    )
