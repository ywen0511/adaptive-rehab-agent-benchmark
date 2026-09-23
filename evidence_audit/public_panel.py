"""Strict public evidence loading shared by analysis and publication paths.

The expected-world manifest must come from the frozen design, not be inferred
from observed successful files. It authenticates selection, not file contents;
retained raw-file hashes and initial-state checks are separate evidence.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path


class PanelInvalid(ValueError):
    """No accepted output may be emitted from this panel."""


def _unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise PanelInvalid(f"duplicate JSON field: {key}")
        value[key] = item
    return value


def read_json(path):
    try:
        return json.loads(Path(path).read_text(), object_pairs_hook=_unique)
    except (OSError, ValueError) as exc:
        raise PanelInvalid(f"unreadable or corrupt JSON: {Path(path).name}") from exc


def identity(task, seed):
    if not isinstance(task, str) or not task or type(seed) is not int or seed < 0:
        raise PanelInvalid("nonempty task and nonnegative integer episode seed required")
    return task, seed


def load(directory: Path, strict=True):
    """Return keyed records; diagnostic non-strict mode also returns all problems."""
    directory = Path(directory)
    out, problems = {}, []
    if not directory.is_dir():
        problems.append("condition directory does not exist")
    files = sorted(directory.rglob("*_run_*.json"))
    if not files and not problems:
        problems.append("condition directory contains no episode records")
    for path in files:
        try:
            rec = read_json(path)
            if not isinstance(rec, dict):
                raise PanelInvalid("episode record must be an object")
            value = rec.get("progression")
            if value is None:
                raise PanelInvalid("no progression field")
            if type(value) not in (float, int) or not math.isfinite(value):
                raise PanelInvalid("non-numeric or non-finite progression")
            key = identity(rec.get("task"), rec.get("ha_episode_seed", rec.get("seed")))
            if key in out:
                raise PanelInvalid("duplicate world identity")
            failures = rec.get("failed_candidates")
            if not isinstance(failures, list):
                raise PanelInvalid("failed_candidates list required; absent is not zero")
            actions = None
            tape = path.with_suffix(".csv")
            if tape.exists():
                with tape.open(newline="") as fh:
                    reader = csv.DictReader(fh)
                    if not reader.fieldnames or "Action" not in reader.fieldnames:
                        raise PanelInvalid("action tape lacks Action column")
                    actions = tuple(row["Action"] for row in reader)
                    if not actions or any(a is None or not a.strip() for a in actions):
                        raise PanelInvalid("empty or incomplete action tape")
            out[key] = {
                "progression": float(value),
                "subs": len(failures),
                "task": key[0],
                "actions": actions,
                "dispatch": rec.get("ha_dispatch_index"),
                "metadata": rec,
            }
        except (PanelInvalid, OSError, csv.Error) as exc:
            problems.append(f"{path.name}: {exc}")
    if strict and problems:
        raise PanelInvalid(f"{directory.name}: {len(problems)} problem(s): {problems[0]}")
    return out if strict else (out, problems)


def require_identity_match(name, panel, reference, expected):
    if len(panel) != expected:
        raise PanelInvalid(f"{name}: {len(panel)} worlds, expected {expected}")
    if reference is not None and set(panel) != set(reference):
        raise PanelInvalid(f"{name}: world identity sets differ despite equal counts")
    return True


class PublicStudy:
    """Validate all manifest-declared conditions before producing any assets."""

    def __init__(self, root, manifest):
        self.root = Path(root).resolve()
        self.manifest = Path(manifest).resolve()
        spec = read_json(self.manifest)
        if spec.get("schema") != "public_panel_manifest_v1" or not spec.get("design_source"):
            raise PanelInvalid("versioned manifest with frozen design_source required")
        conditions = spec.get("conditions")
        if not isinstance(conditions, list) or not conditions:
            raise PanelInvalid("nonempty expected condition manifest required")
        self.panels = {}
        for condition in conditions:
            rel = condition.get("directory")
            if not isinstance(rel, str) or Path(rel).is_absolute() or ".." in Path(rel).parts:
                raise PanelInvalid("condition directory must remain inside the panel root")
            path = (self.root / rel).resolve()
            if not path.is_relative_to(self.root) or path in self.panels:
                raise PanelInvalid("duplicate or escaping condition directory")
            expected = condition.get("worlds")
            if not isinstance(expected, list) or not expected:
                raise PanelInvalid("explicit expected worlds required")
            keys = [identity(w["task"], w["seed"]) for w in expected]
            if len(set(keys)) != len(keys):
                raise PanelInvalid("duplicate expected world identity")
            panel = load(path)
            require_identity_match(rel, panel, keys, len(keys))
            require_tapes = condition.get("require_action_tapes", True)
            if type(require_tapes) is not bool:
                raise PanelInvalid("require_action_tapes must be boolean")
            for record in panel.values():
                if require_tapes and not record["actions"]:
                    raise PanelInvalid(f"{rel}: required action tape absent")
                for key, value in condition.get("metadata", {}).items():
                    if record["metadata"].get(key) != value:
                        raise PanelInvalid(f"{rel}: condition metadata mismatch: {key}")
            self.panels[path] = panel

    def load(self, directory):
        path = Path(directory).resolve()
        if path not in self.panels:
            raise PanelInvalid(f"condition missing from trusted manifest: {path.name}")
        return self.panels[path]

    def receipt(self):
        return {
            "schema": "public_panel_validation_v1",
            "status": "passed",
            "manifest_sha256": hashlib.sha256(self.manifest.read_bytes()).hexdigest(),
            "conditions": len(self.panels),
            "rows": sum(len(p) for p in self.panels.values()),
        }
