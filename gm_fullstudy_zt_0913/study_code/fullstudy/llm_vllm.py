"""Batched local open-weight inference (vLLM) with pinned weights and full call records.

Import this module only in GPU worker processes. The process must not have initialized CUDA
before constructing the engine (vLLM EngineCore is spawned).
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from .common import HF_HUB, MODEL_ID, RUNS, sha256_file, utc_now, write_json

os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
os.environ.setdefault("VLLM_USE_FLASHINFER_SAMPLER", "0")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

WEIGHT_SUFFIXES = {".safetensors", ".json", ".txt", ".model", ".jinja", ".tiktoken"}


def snapshot_dir(model_id: str = MODEL_ID) -> tuple[Path, str]:
    root = HF_HUB / ("models--" + model_id.replace("/", "--"))
    revision = (root / "refs/main").read_text().strip()
    path = root / "snapshots" / revision
    if not (path / "config.json").exists() or not list(path.glob("*.safetensors")):
        raise FileNotFoundError(f"Local snapshot missing for {model_id}@{revision}")
    return path, revision


def model_manifest(model_id: str = MODEL_ID) -> dict:
    """SHA-256 of every weight/tokenizer file, cached per revision; sizes re-checked each load."""
    path, revision = snapshot_dir(model_id)
    cache = RUNS.parent / "model_manifests" / f"{model_id.replace('/', '--')}@{revision}.json"
    files = sorted(p for p in path.iterdir() if p.suffix in WEIGHT_SUFFIXES)
    if cache.exists():
        manifest = json.loads(cache.read_text())
        current = {p.name: p.stat().st_size for p in files}
        recorded = {r["path"]: r["size_bytes"] for r in manifest["files"]}
        if current != recorded:
            raise ValueError("Local model files changed since the pinned manifest")
        return manifest
    manifest = {
        "model_id": model_id,
        "revision": revision,
        "created_utc": utc_now(),
        "files": [{"path": p.name, "size_bytes": p.stat().st_size, "sha256": sha256_file(p)} for p in files],
    }
    cache.parent.mkdir(parents=True, exist_ok=True)
    write_json(cache, manifest)
    return manifest


def split_thinking(text):
    """(final_answer_text_or_None, reasoning_chars). Unclosed reasoning = no committed answer."""
    if text is None:
        return None, 0
    if "</think>" in text:
        head, answer = text.split("</think>", 1)
        return answer.strip(), len(head)
    if "<think>" in text:
        return None, len(text)
    return text, 0


class VLLMBackend:
    def __init__(
        self,
        model_id: str = MODEL_ID,
        max_model_len: int = 8192,
        max_input_tokens: int = 4096,
        max_new_tokens: int = 512,
        gpu_memory_utilization: float = 0.90,
        max_num_seqs: int = 256,
        max_num_batched_tokens: int | None = None,
        tensor_parallel_size: int = 1,
        enable_thinking: bool = False,
    ):
        import torch

        if torch.cuda.is_initialized():
            raise RuntimeError("CUDA initialized in parent before vLLM engine construction")
        from transformers import AutoConfig, AutoTokenizer
        from vllm import LLM, SamplingParams

        self.model_id = model_id
        self.manifest = model_manifest(model_id)
        path, revision = snapshot_dir(model_id)
        config = AutoConfig.from_pretrained(str(path), local_files_only=True)
        native = getattr(config, "max_position_embeddings", None) or getattr(
            getattr(config, "text_config", None), "max_position_embeddings", None)
        if native is not None and native < max_model_len:
            max_model_len = int(native)
            max_input_tokens = min(max_input_tokens, max_model_len - max_new_tokens)
        self.tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True)
        self.max_input_tokens = max_input_tokens
        self.max_new_tokens = max_new_tokens
        self.enable_thinking = enable_thinking
        extra = {"max_num_batched_tokens": max_num_batched_tokens} if max_num_batched_tokens else {}
        self.engine = LLM(
            model=str(path),
            tokenizer=str(path),
            dtype="bfloat16",
            max_model_len=max_model_len,
            gpu_memory_utilization=gpu_memory_utilization,
            enable_prefix_caching=True,
            max_num_seqs=max_num_seqs,
            seed=0,
            trust_remote_code=False,
            tensor_parallel_size=tensor_parallel_size,
            **extra,
        )
        self.SamplingParams = SamplingParams
        self.sampling = SamplingParams(n=1, temperature=0.0, top_p=1.0, max_tokens=max_new_tokens, seed=0)
        # vLLM SamplingParams is a msgspec Struct: verify every requested field actually took.
        assert (self.sampling.n, self.sampling.max_tokens) == (1, max_new_tokens)
        assert self.sampling.temperature == 0.0 and self.sampling.top_p == 1.0
        import transformers
        import vllm

        self.identity = {
            "backend": "vllm_local_open_weight",
            "model_id": model_id,
            "model_revision": revision,
            "model_manifest_sha256": hashlib.sha256(repr(self.manifest["files"]).encode()).hexdigest(),
            "chat_template": f"tokenizer.apply_chat_template(enable_thinking={enable_thinking})",
            "decoding": {"temperature": 0.0, "top_p": 1.0, "n": 1, "seed": 0},
            "max_new_tokens": max_new_tokens,
            "max_input_tokens": max_input_tokens,
            "max_model_len": max_model_len,
            "tensor_parallel_size": tensor_parallel_size,
            "enable_thinking": enable_thinking,
            "dtype": "bfloat16",
            "prefix_caching": True,
            "vllm": vllm.__version__,
            "torch": torch.__version__,
            "transformers": transformers.__version__,
        }

    def render(self, messages: list[dict]) -> str:
        return self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=self.enable_thinking
        )

    def count(self, prompt: str) -> int:
        return len(self.tokenizer(prompt, add_special_tokens=False).input_ids)

    def params_for(self, allowed_doses):
        if allowed_doses is None:
            return self.sampling
        from vllm.sampling_params import StructuredOutputsParams

        schema = {
            "type": "object",
            "properties": {"normalized_dose": {"enum": list(allowed_doses)}},
            "required": ["normalized_dose"],
            "additionalProperties": False,
        }
        sp = self.SamplingParams(n=1, temperature=0.0, top_p=1.0, max_tokens=self.max_new_tokens, seed=0,
                                 structured_outputs=StructuredOutputsParams(json=schema))
        assert sp.structured_outputs is not None and sp.max_tokens == self.max_new_tokens
        return sp

    def generate(self, conversations: list[list[dict]], allowed=None) -> list[dict]:
        """One reply record per conversation, in input order. Oversize inputs are NOT sent.

        allowed: optional per-conversation list of feasible normalized doses for constrained decoding.
        """
        prompts = [self.render(m) for m in conversations]
        counts = [self.count(p) for p in prompts]
        send = [i for i, n in enumerate(counts) if n <= self.max_input_tokens]
        results: list[dict] = [
            {"raw": None, "answer": None, "error": "input_over_limit_not_sent", "input_tokens": counts[i],
             "output_tokens": 0, "reasoning_chars": 0, "finish_reason": None, "batch_latency_seconds": 0.0}
            for i in range(len(prompts))
        ]
        if send:
            started = time.monotonic()
            params = [self.params_for(allowed[i] if allowed else None) for i in send]
            outputs = self.engine.generate([prompts[i] for i in send], params, use_tqdm=False)
            elapsed = time.monotonic() - started
            for i, out in zip(send, outputs):
                completion = out.outputs[0]
                answer, reasoning = split_thinking(completion.text) if self.enable_thinking else (completion.text, 0)
                results[i] = {
                    "raw": completion.text,
                    "answer": answer,
                    "error": None,
                    "input_tokens": len(out.prompt_token_ids),
                    "output_tokens": len(completion.token_ids),
                    "reasoning_chars": reasoning,
                    "finish_reason": completion.finish_reason,
                    "batch_latency_seconds": elapsed,
                    "batch_size": len(send),
                }
        return results


class FakeBackend:
    """Offline unit-test double only (never used for reported results)."""

    identity = {"backend": "fake_offline_test_double", "model_id": None}
    max_input_tokens = 4096

    def __init__(self, reply_fn):
        self.reply_fn = reply_fn

    def generate(self, conversations, allowed=None):
        out = []
        for m in conversations:
            raw = self.reply_fn(m)
            out.append({"raw": raw, "answer": raw, "error": None, "input_tokens": sum(len(x["content"]) for x in m) // 4,
                        "output_tokens": 8, "reasoning_chars": 0, "finish_reason": "stop",
                        "batch_latency_seconds": 0.0, "batch_size": len(conversations)})
        return out
