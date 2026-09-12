"""Implemented lazy transports. Public constructors remain behind the zero-cost lock.

No provider SDK/GPU/CLI is imported or executed by importing this module. Deployment
acceptance and explicit owner release are required before changing the delivery guard.
"""

from __future__ import annotations

import json
import os
import selectors
import signal
import subprocess
import time
from pathlib import Path

from .data import sha256
from .delivery import SECRET_PATTERNS, checked, inventory, require_operation
from .runtime import StopRun


def envelope(raw, input_tokens=None, output_tokens=None, error=None, **metadata):
    return {
        "reply": {
            "raw": raw,
            "error": error,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        },
        "metadata": metadata,
    }


def cli_command(provider, executable, model, messages):
    if not model or len(messages) != 2 or [m["role"] for m in messages] != ["system", "user"]:
        raise ValueError("Model and two selected messages required")
    if provider == "claude":
        # Deliberately NOT --bare: current bare mode does not use subscription auth.
        return (
            [
                str(executable),
                "-p",
                "--output-format",
                "json",
                "--model",
                model,
                "--tools",
                "",
                "--disallowedTools",
                "mcp__*",
                "--max-turns",
                "1",
                "--system-prompt",
                messages[0]["content"],
            ],
            messages[1]["content"],
        )
    if provider == "codex":
        # Read-only is NOT confidentiality isolation. External filesystem/tool acceptance
        # remains mandatory; emitted command/tool events are rejected after capture.
        return (
            [
                str(executable),
                "exec",
                "--json",
                "--ephemeral",
                "--skip-git-repo-check",
                "--sandbox",
                "read-only",
                "--model",
                model,
                "-",
            ],
            json.dumps(messages, ensure_ascii=False),
        )
    raise ValueError("Only official claude/codex tools supported; no API fallback")


def parse_cli(provider, stdout, stderr, returncode):
    evidence = {
        "stdout": stdout,
        "stderr": stderr,
        "returncode": returncode,
        "comparison": "cli_agent_system_not_bare_model",
        "actual_model_revision": None,
    }
    try:
        if returncode:
            return {**envelope(None, error="transport_error", **evidence), "stop": "cli_failed"}
        if provider == "claude":
            obj = json.loads(stdout)
            if obj.get("is_error") or obj.get("subtype") != "success":
                return {**envelope(None, error="transport_error", **evidence), "stop": "cli_failed"}
            usage = obj.get("usage", {})
            incoming = [
                usage.get(k)
                for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
            ]
            n_in = sum(incoming) if all(type(n) is int for n in incoming) else None
            return envelope(obj["result"], n_in, usage.get("output_tokens"), **evidence)
        events = [json.loads(line) for line in stdout.splitlines() if line.strip()]
        allowed = {"agent_message", "reasoning"}
        if any(
            e.get("type") in {"error", "turn.failed"}
            or ("item" in e and e["item"].get("type") not in allowed)
            for e in events
        ):
            return {
                **envelope(None, error="transport_error", **evidence),
                "stop": "unexpected_cli_event_or_tool",
            }
        messages = [
            e["item"]["text"]
            for e in events
            if e.get("type") == "item.completed"
            and e.get("item", {}).get("type") == "agent_message"
        ]
        turns = [e for e in events if e.get("type") == "turn.completed"]
        if len(turns) != 1 or len(messages) != 1:
            raise ValueError("Unexpected CLI event shape")
        usage = turns[0].get("usage", {})
        return envelope(
            messages[0], usage.get("input_tokens"), usage.get("output_tokens"), **evidence
        )
    except (ValueError, KeyError, TypeError):
        return {
            **envelope(None, error="transport_error", **evidence),
            "stop": "unrecognized_cli_output",
        }


def bounded_process(command, stdin, cwd, seconds=60, byte_limit=1048576):
    """No shell interpolation; captured process output remains on disk on failure.

    Caller supplies a NEW isolated directory. No project/raw data mount is allowed by
    the deployment contract. This helper itself is not an OS confidentiality sandbox.
    """
    if not 0 < seconds <= 120 or not 0 < byte_limit <= 1048576:
        raise ValueError("Process resource caps exceeded")
    cwd = Path(cwd)
    if any(cwd.iterdir()):
        raise ValueError("A new empty isolated per-request directory is required")
    # Refuse dangerous auth/provider overrides by NAME, without printing their values.
    denied = {
        "OPENAI_API_KEY",
        "CODEX_API_KEY",
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "OPENAI_BASE_URL",
        "ANTHROPIC_BASE_URL",
        "CLAUDE_CODE_USE_BEDROCK",
        "CLAUDE_CODE_USE_VERTEX",
        "CLAUDE_CODE_USE_FOUNDRY",
    }
    if denied.intersection(os.environ):
        raise StopRun("api_or_provider_override_present")
    env = {
        k: v
        for k, v in os.environ.items()
        if k in {"PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "SYSTEMROOT"}
    }
    captured = {"stdout.log": bytearray(), "stderr.log": bytearray()}
    with (cwd / "stdin.txt").open("x+b") as inp:
        inp.write(stdin.encode())
        inp.seek(0)
        process = subprocess.Popen(
            command,
            stdin=inp,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=cwd,
            env=env,
            start_new_session=True,
        )
        deadline = time.monotonic() + seconds
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ, "stdout.log")
        selector.register(process.stderr, selectors.EVENT_READ, "stderr.log")
        try:
            while selector.get_map():
                if time.monotonic() > deadline:
                    raise StopRun("process_timeout_or_output_cap_uncertain_no_retry")
                for key, _ in selector.select(timeout=0.02):
                    data = os.read(key.fileobj.fileno(), 65536)
                    if not data:
                        selector.unregister(key.fileobj)
                        continue
                    available = byte_limit - sum(map(len, captured.values()))
                    captured[key.data].extend(data[:available])
                    if len(data) > available:
                        raise StopRun("process_output_cap_uncertain_no_retry")
            process.wait(timeout=max(0.01, deadline - time.monotonic()))
        finally:
            selector.close()
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            process.stdout.close()
            process.stderr.close()
            # Bound in-memory capture and redact known secret shapes BEFORE disk writes.
            # This is a defense-in-depth scan, not exhaustive detection of arbitrary secrets.
            for name, value in captured.items():
                clean = bytes(value)
                for pattern in SECRET_PATTERNS:
                    clean = pattern.sub(b"[REDACTED_SECRET]", clean)
                (cwd / name).write_bytes(clean)
    return (
        (cwd / "stdout.log").read_text(errors="replace"),
        (cwd / "stderr.log").read_text(errors="replace"),
        process.returncode,
    )


class SubscriptionCLI:
    def __init__(self, config, workspace_factory):
        require_operation("subscription_cli")  # before binary, auth or environment inspection
        self.config, self.workspace_factory = config, workspace_factory
        for key in ("subscription_no_overage_verified", "isolation_verified", "owner_released"):
            if config.get(key) is not True:
                raise ValueError("Missing independently reviewed deployment release")
        if sha256(Path(config["executable"])) != config["executable_sha256"]:
            raise ValueError("CLI executable changed")
        self.identity = {
            k: config[k] for k in ("provider", "model", "executable_sha256", "cli_version")
        }

    def reserve_tokens(self, request):
        # This is an approved conservative reservation, NOT a tokenizer guarantee.
        return self.config["reservation_tokens_per_attempt"]

    def __call__(self, request):
        require_operation("subscription_cli")
        command, stdin = cli_command(
            self.config["provider"],
            self.config["executable"],
            self.config["model"],
            request["messages"],
        )
        out, err, code = bounded_process(
            command, stdin, self.workspace_factory(), self.config["timeout_seconds"]
        )
        if "[REDACTED_SECRET]" in out + err:
            raise StopRun("credential_shaped_output_redacted_requires_review")
        return parse_cli(self.config["provider"], out, err, code)


class LocalTransformers:
    def __init__(self, config):
        require_operation("local_gpu")  # NO torch import/download/device probe before release
        root = Path(config["model_directory"])
        if inventory(root) != config["model_files"]:
            raise ValueError("Pinned local model directory differs")
        for entry in config["model_files"]:
            checked(root, entry["path"])
        if config.get("zero_cost_allocation_verified") is not True:
            raise ValueError("Free GPU allocation must be independently verified")
        import torch
        import transformers

        if (
            torch.__version__ != config["torch_version"]
            or transformers.__version__ != config["transformers_version"]
        ):
            raise ValueError("Runtime versions differ from accepted deployment")
        self.config = config
        self.tokenizer = transformers.AutoTokenizer.from_pretrained(
            root, local_files_only=True, trust_remote_code=False
        )
        self.model = transformers.AutoModelForCausalLM.from_pretrained(
            root, local_files_only=True, trust_remote_code=False, use_safetensors=True
        )
        self.model.to(config["device"])
        self.model.eval()
        self.identity = {
            k: config[k]
            for k in (
                "model_id",
                "model_revision",
                "torch_version",
                "transformers_version",
                "model_files",
            )
        }

    def encode(self, request):
        encoded = self.tokenizer.apply_chat_template(
            request["messages"], tokenize=True, add_generation_prompt=True, return_tensors="pt"
        )
        if encoded.shape[-1] > self.config["max_input_tokens"]:
            raise StopRun("input_tokens_exceed_limit_no_truncation")
        return encoded

    def reserve_tokens(self, request):
        return self.encode(request).shape[-1] + self.config["max_new_tokens"]

    def __call__(self, request):
        require_operation("local_gpu")
        import torch

        ids = self.encode(request).to(self.config["device"])
        with torch.inference_mode():
            result = self.model.generate(
                ids, do_sample=False, num_beams=1, max_new_tokens=self.config["max_new_tokens"]
            )
        count = ids.shape[-1]
        return envelope(
            self.tokenizer.decode(result[0, count:], skip_special_tokens=True),
            count,
            result.shape[-1] - count,
            model=self.identity,
        )
