"""Download pinned real backbone weights (safetensors + tokenizer/config) into the shared HF cache."""

from __future__ import annotations

import json
import os
import sys

# The study runtime is offline by default; this CPU download job is the only online step.
os.environ["HF_HUB_OFFLINE"] = "0"
os.environ["TRANSFORMERS_OFFLINE"] = "0"
from huggingface_hub import HfApi, get_token, snapshot_download  # noqa: E402

MODELS = ["meta-llama/Llama-3.1-8B-Instruct", "google/gemma-3-12b-it", "Qwen/Qwen3-14B", "Qwen/Qwen3-30B-A3B",
          "microsoft/phi-4"]
PATTERNS = ["*.safetensors", "*.json", "*.model", "*.txt", "*.jinja", "tokenizer*", "*.tiktoken"]


def main():
    token = get_token()
    api = HfApi(token=token)
    record = {}
    for mid in MODELS:
        info = api.model_info(mid)
        path = snapshot_download(mid, revision=info.sha, allow_patterns=PATTERNS, token=token, max_workers=8)
        record[mid] = {"revision": info.sha, "path": path}
        print("DOWNLOADED", mid, info.sha, flush=True)
    print(json.dumps(record, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
