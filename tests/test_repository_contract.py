from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_required_contract_files_exist() -> None:
    required = [
        "README.md",
        "AGENTS.md",
        "docs/SCIENTIFIC_CONTRACT.md",
        "docs/ENVIRONMENT_SPEC.md",
        "docs/EVALUATION_PROTOCOL.md",
        "docs/DATA_AND_ARTIFACTS.md",
        "docs/OUTPUT_CONTRACT.md",
        "docs/IMPLEMENTATION_PLAN.md",
        "reference/adaptive_visit_ssm/BUNDLE_MANIFEST.json",
        "reference/supplemental_stage33_34/MANIFEST.json",
        "docs/SCIENTIFIC_AUDIT.md",
        "docs/CPU_FOUNDATION.md",
        "uv.lock",
    ]
    assert not [path for path in required if not (ROOT / path).is_file()]


def test_active_python_does_not_import_legacy_or_reference() -> None:
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "legacy.mal" not in text
        assert "reference.adaptive_visit_ssm" not in text


def test_active_files_have_no_user_specific_paths() -> None:
    banned = "/" + "Users" + "/" + "yanwen"
    for directory in (ROOT / "src", ROOT / "tests", ROOT / "configs", ROOT / "scripts"):
        for path in directory.rglob("*"):
            if path.is_file() and path.suffix in {".py", ".yaml", ".yml", ".json"}:
                text = path.read_text(encoding="utf-8", errors="ignore")
                assert banned not in text, path
