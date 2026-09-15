"""Backends for Stage C/D: pinned local vLLM (GPU worker only) and a fake backend for offline tests.

The vLLM backend never reads a mutable `refs/main`: it opens `snapshots/<frozen revision>` and verifies every
file against the frozen SHA-256 manifest before model construction. Greedy, no thinking, <=128 new tokens,
<=12,000 input tokens (oversized prompts are not sent), <=32 in-flight sequences, <=80% VRAM.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

MAX_INPUT_TOKENS = 12000
MAX_NEW_TOKENS = 128
MAX_NUM_SEQS = 32
GPU_MEMORY_UTILIZATION = 0.80


def sha256_file(path, chunk=1 << 24):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def git_blob_sha1(path):
    data = Path(path).read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def snapshot_manifest(hub: Path, model_id: str, revision: str):
    """Full manifest of an explicit snapshot. Also checks HF cache blob identities:
    LFS blobs are named by content SHA-256, small files by git blob SHA-1."""
    snap = hub / ("models--" + model_id.replace("/", "--")) / "snapshots" / revision
    if not (snap / "config.json").exists():
        raise FileNotFoundError("explicit snapshot missing")
    files = []
    for p in sorted(q for q in snap.rglob("*") if q.is_file()):
        digest = sha256_file(p)
        blob = os.path.basename(os.readlink(p)) if p.is_symlink() else None
        blob_ok = blob is None or blob == digest or (len(blob) == 40 and blob == git_blob_sha1(p))
        files.append({"path": str(p.relative_to(snap)), "size_bytes": p.stat().st_size, "sha256": digest,
                      "hub_blob_id": blob, "hub_blob_id_matches_content": blob_ok})
    index = snap / "model.safetensors.index.json"
    shards = sorted(set(json.loads(index.read_text())["weight_map"].values())) if index.exists() else []
    present = {f["path"] for f in files}
    return {"model_id": model_id, "revision": revision, "files": files,
            "safetensors_shards_expected": shards, "all_shards_present": all(s in present for s in shards),
            "all_blob_ids_match": all(f["hub_blob_id_matches_content"] for f in files)}


class FakeBackend:
    """Deterministic offline double. reply_fn(request) -> str | Exception | dict(raw, finish_reason)."""

    def __init__(self, reply_fn, model_id="fake/offline", fail_after=None):
        self.reply_fn, self.calls, self.fail_after = reply_fn, 0, fail_after
        self.identity = {"backend": "offline_fake", "model_id": model_id, "model_revision": "fake",
                         "max_new_tokens": MAX_NEW_TOKENS, "max_input_tokens": MAX_INPUT_TOKENS, "decoding": "greedy"}

    def count(self, request):
        return max(1, len(json.dumps(request["messages"])) // 4)

    def reserve_tokens(self, request):
        return self.count(request) + MAX_NEW_TOKENS

    def generate(self, requests):
        out = []
        for req in requests:
            if self.fail_after is not None and self.calls >= self.fail_after:
                raise RuntimeError("injected backend crash")
            self.calls += 1
            res = self.reply_fn(req)
            n = self.count(req)
            if isinstance(res, Exception):
                out.append({"raw": None, "error": type(res).__name__, "input_tokens": n, "output_tokens": 0,
                            "finish_reason": None, "prompt_sha256": None})
                continue
            if isinstance(res, str):
                res = {"raw": res, "finish_reason": "stop"}
            out.append({"raw": res["raw"], "error": None, "input_tokens": n,
                        "output_tokens": max(1, len(res["raw"] or "") // 4), "finish_reason": res["finish_reason"],
                        "prompt_sha256": hashlib.sha256(json.dumps(req["messages"]).encode()).hexdigest()})
        return out


class VLLMBackend:
    """Construct only inside the GPU worker, after the live preflight has passed."""

    def __init__(self, hub: Path, model_id: str, revision: str, frozen_manifest: dict, max_model_len=12160):
        os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
        os.environ.setdefault("VLLM_USE_FLASHINFER_SAMPLER", "0")
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        current = snapshot_manifest(hub, model_id, revision)
        if [(f["path"], f["size_bytes"], f["sha256"]) for f in current["files"]] != \
                [(f["path"], f["size_bytes"], f["sha256"]) for f in frozen_manifest["files"]]:
            raise RuntimeError("model files differ from the frozen manifest")
        import torch

        if torch.cuda.is_initialized():
            raise RuntimeError("CUDA initialized before engine construction")
        import transformers
        import vllm
        from transformers import AutoTokenizer
        from vllm import LLM, SamplingParams

        path = hub / ("models--" + model_id.replace("/", "--")) / "snapshots" / revision
        self.tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True)
        self.engine = LLM(model=str(path), tokenizer=str(path), dtype="bfloat16", max_model_len=max_model_len,
                          gpu_memory_utilization=GPU_MEMORY_UTILIZATION, enable_prefix_caching=True,
                          max_num_seqs=MAX_NUM_SEQS, seed=0, trust_remote_code=False)
        self.SamplingParams = SamplingParams
        self.sampling = SamplingParams(n=1, temperature=0.0, top_p=1.0, max_tokens=MAX_NEW_TOKENS, seed=0)
        assert (self.sampling.n, self.sampling.max_tokens, self.sampling.temperature, self.sampling.top_p) == (1, MAX_NEW_TOKENS, 0.0, 1.0)
        template = self.tokenizer.chat_template if isinstance(self.tokenizer.chat_template, str) else json.dumps(self.tokenizer.chat_template)
        self.identity = {"backend": "vllm_local_open_weight", "model_id": model_id, "model_revision": revision,
                         "manifest_sha256": hashlib.sha256(json.dumps(frozen_manifest["files"], sort_keys=True).encode()).hexdigest(),
                         "chat_template_sha256": hashlib.sha256(template.encode()).hexdigest(),
                         "chat_template_call": "apply_chat_template(add_generation_prompt=True, enable_thinking=False)",
                         "decoding": {"temperature": 0.0, "top_p": 1.0, "n": 1, "seed": 0}, "max_new_tokens": MAX_NEW_TOKENS,
                         "max_input_tokens": MAX_INPUT_TOKENS, "max_model_len": max_model_len, "max_num_seqs": MAX_NUM_SEQS,
                         "gpu_memory_utilization": GPU_MEMORY_UTILIZATION, "dtype": "bfloat16", "prefix_caching": True,
                         "vllm": vllm.__version__, "torch": torch.__version__, "transformers": transformers.__version__}

    def render(self, request):
        return self.tokenizer.apply_chat_template(request["messages"], tokenize=False, add_generation_prompt=True,
                                                  enable_thinking=False)

    def count(self, request):
        return len(self.tokenizer(self.render(request), add_special_tokens=False).input_ids)

    def reserve_tokens(self, request):
        return self.count(request) + MAX_NEW_TOKENS

    def params(self, request):
        allowed = request.get("allowed_doses")
        if allowed is None:
            return self.sampling
        from vllm.sampling_params import StructuredOutputsParams

        schema = {"type": "object", "properties": {"normalized_dose": {"enum": list(allowed)}},
                  "required": ["normalized_dose"], "additionalProperties": False}
        sp = self.SamplingParams(n=1, temperature=0.0, top_p=1.0, max_tokens=MAX_NEW_TOKENS, seed=0,
                                 structured_outputs=StructuredOutputsParams(json=schema))
        assert sp.structured_outputs is not None and sp.max_tokens == MAX_NEW_TOKENS and sp.temperature == 0.0
        return sp

    def generate(self, requests):
        prompts = [self.render(r) for r in requests]
        counts = [len(self.tokenizer(p, add_special_tokens=False).input_ids) for p in prompts]
        out = [{"raw": None, "error": "input_over_limit_not_sent", "input_tokens": n, "output_tokens": 0,
                "finish_reason": None, "prompt_sha256": hashlib.sha256(p.encode()).hexdigest()}
               for p, n in zip(prompts, counts)]
        send = [i for i, n in enumerate(counts) if n <= MAX_INPUT_TOKENS]
        if send:
            started = time.monotonic()
            try:
                results = self.engine.generate([prompts[i] for i in send], [self.params(requests[i]) for i in send],
                                               use_tqdm=False)
            except Exception as exc:  # a service error is an outcome for every request in the batch
                for i in send:
                    out[i].update(error="service_error:" + type(exc).__name__)
                return out
            elapsed = time.monotonic() - started
            for i, r in zip(send, results):
                c = r.outputs[0]
                out[i] = {"raw": c.text, "error": None, "input_tokens": len(r.prompt_token_ids),
                          "output_tokens": len(c.token_ids), "finish_reason": c.finish_reason,
                          "prompt_sha256": hashlib.sha256(prompts[i].encode()).hexdigest(),
                          "batch_size": len(send), "batch_latency_seconds": elapsed}
        return out
