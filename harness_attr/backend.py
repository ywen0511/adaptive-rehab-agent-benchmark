"""Pinned local vLLM backend for the harness-attribution study (GPU worker only).

Differences from followup24.backend.VLLMBackend: per-family non-thinking handling, native context clamping,
a documented fallback when a chat template rejects a system turn, and a configurable new-token budget.
Weights are opened at an explicit snapshot revision and verified against the frozen SHA-256 manifest first.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from followup24.backend import snapshot_manifest

MAX_INPUT_TOKENS = 12000
MAX_NUM_SEQS = 32
GPU_MEMORY_UTILIZATION = 0.80
NO_THINK_KWARG = ("Qwen/Qwen3-", "Qwen/Qwen3.5-", "HuggingFaceTB/SmolLM3")


class StudyBackend:
    def __init__(self, hub: Path, model_id: str, revision: str, frozen_manifest: dict, max_new_tokens: int = 160,
                 max_model_len: int = 12288):
        os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
        os.environ.setdefault("VLLM_USE_FLASHINFER_SAMPLER", "0")
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        current = snapshot_manifest(hub, model_id, revision)
        if [(f["path"], f["sha256"]) for f in current["files"]] != [(f["path"], f["sha256"]) for f in frozen_manifest["files"]]:
            raise RuntimeError("model files differ from the frozen manifest")
        import torch

        if torch.cuda.is_initialized():
            raise RuntimeError("CUDA initialized before engine construction")
        import transformers
        import vllm
        from transformers import AutoConfig, AutoTokenizer
        from vllm import LLM, SamplingParams

        path = hub / ("models--" + model_id.replace("/", "--")) / "snapshots" / revision
        config = AutoConfig.from_pretrained(str(path), local_files_only=True)
        native = getattr(config, "max_position_embeddings", None) or getattr(
            getattr(config, "text_config", None), "max_position_embeddings", None)
        if native is not None:
            max_model_len = min(max_model_len, int(native))
        self.max_new_tokens = max_new_tokens
        self.max_input_tokens = min(MAX_INPUT_TOKENS, max_model_len - max_new_tokens)
        self.model_id = model_id
        self.tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True)
        self.no_think = model_id.startswith(NO_THINK_KWARG)
        self.system_mode = "system_turn"
        self.engine = LLM(model=str(path), tokenizer=str(path), dtype="bfloat16", max_model_len=max_model_len,
                          gpu_memory_utilization=GPU_MEMORY_UTILIZATION, enable_prefix_caching=True,
                          max_num_seqs=MAX_NUM_SEQS, seed=0, trust_remote_code=False)
        self.SamplingParams = SamplingParams
        self.sampling = SamplingParams(n=1, temperature=0.0, top_p=1.0, max_tokens=max_new_tokens, seed=0)
        assert (self.sampling.n, self.sampling.max_tokens, self.sampling.temperature, self.sampling.top_p) == \
               (1, max_new_tokens, 0.0, 1.0)
        probe = self.render({"messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]})
        template = self.tokenizer.chat_template if isinstance(self.tokenizer.chat_template, str) else json.dumps(self.tokenizer.chat_template)
        self.identity = {"backend": "vllm_local_open_weight", "model_id": model_id, "model_revision": revision,
                         "manifest_sha256": hashlib.sha256(json.dumps(frozen_manifest["files"], sort_keys=True).encode()).hexdigest(),
                         "chat_template_sha256": hashlib.sha256((template or "").encode()).hexdigest(),
                         "system_mode": self.system_mode, "non_thinking_kwarg": self.no_think,
                         "rendered_probe_sha256": hashlib.sha256(probe.encode()).hexdigest(),
                         "decoding": {"temperature": 0.0, "top_p": 1.0, "n": 1, "seed": 0},
                         "max_new_tokens": max_new_tokens, "max_input_tokens": self.max_input_tokens,
                         "max_model_len": max_model_len, "max_num_seqs": MAX_NUM_SEQS,
                         "gpu_memory_utilization": GPU_MEMORY_UTILIZATION, "dtype": "bfloat16", "prefix_caching": True,
                         "vllm": vllm.__version__, "torch": torch.__version__, "transformers": transformers.__version__}

    def render(self, request):
        messages = request["messages"]
        kwargs = {"enable_thinking": False} if self.no_think else {}
        try:
            return self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, **kwargs)
        except Exception:
            merged = [{"role": "user", "content": messages[0]["content"] + "\n\n" + messages[1]["content"]}] + list(messages[2:])
            self.system_mode = "system_merged_into_first_user_turn"
            return self.tokenizer.apply_chat_template(merged, tokenize=False, add_generation_prompt=True, **kwargs)

    def count(self, request):
        return len(self.tokenizer(self.render(request), add_special_tokens=False).input_ids)

    def reserve_tokens(self, request):
        return self.count(request) + self.max_new_tokens

    def params(self, request):
        allowed = request.get("allowed_doses")
        if allowed is None:
            return self.sampling
        from vllm.sampling_params import StructuredOutputsParams

        schema = {"type": "object", "properties": {"normalized_dose": {"enum": list(allowed)}},
                  "required": ["normalized_dose"], "additionalProperties": False}
        sp = self.SamplingParams(n=1, temperature=0.0, top_p=1.0, max_tokens=self.max_new_tokens, seed=0,
                                 structured_outputs=StructuredOutputsParams(json=schema))
        assert sp.structured_outputs is not None and sp.temperature == 0.0
        return sp

    def generate(self, requests):
        prompts = [self.render(r) for r in requests]
        counts = [len(self.tokenizer(p, add_special_tokens=False).input_ids) for p in prompts]
        out = [{"raw": None, "error": "input_over_limit_not_sent", "input_tokens": n, "output_tokens": 0,
                "finish_reason": None, "prompt_sha256": hashlib.sha256(p.encode()).hexdigest()}
               for p, n in zip(prompts, counts)]
        send = [i for i, n in enumerate(counts) if n <= self.max_input_tokens]
        if send:
            started = time.monotonic()
            try:
                results = self.engine.generate([prompts[i] for i in send], [self.params(requests[i]) for i in send],
                                               use_tqdm=False)
            except Exception as exc:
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
