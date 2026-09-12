"""Bounded final numeric acceptance, retaining each failed and successful receipt."""

import json
import time
import traceback
import uuid

from .artifacts import environment_provenance, write_json
from .data import ROOT, sha256, verify_manuscript_supplement, verify_supplement
from .night_resources import require_supervisor


def run():
    require_supervisor()
    identity = uuid.uuid4().hex[:12]
    path = ROOT / f"reports/night_20260911/acceptance_{identity}.json"
    receipt = {"environment": environment_provenance(), "checks": [], "status": "running"}

    def check(name, function):
        start = time.monotonic()
        try:
            result = function()
            if result is False:
                raise AssertionError("Check returned false")
            row = {"name": name, "status": "passed", "result": result}
        except Exception as error:
            row = {
                "name": name,
                "status": "failed",
                "error": repr(error),
                "traceback": traceback.format_exc(),
            }
        row["elapsed_seconds"] = time.monotonic() - start
        receipt["checks"].append(row)
        write_json(path, receipt)
        print(json.dumps(row), flush=True)

    def tests():
        import pytest

        (ROOT / ".handoff_checks").mkdir(exist_ok=True)

        code = pytest.main(
            [
                str(ROOT / "tests"),
                "-q",
                "--basetemp",
                str(ROOT / f".handoff_checks/tests_{identity}"),
            ]
        )
        if code != 0:
            raise AssertionError(f"pytest exit {code}")
        return int(code)

    check("pytest", tests)
    check("supplement_integrity", lambda: verify_supplement()["bundle_version"])
    check("manuscript_integrity", lambda: verify_manuscript_supplement()["bundle_version"])

    from .night_atlas import validate as atlas_validate
    from .night_decomposition import validate as decomposition_validate
    from .night_language import validate as language_validate
    from .night_priors import validate as prior_validate

    for kind, validator in (
        ("atlas", atlas_validate),
        ("priors", prior_validate),
        ("language", language_validate),
        ("decomposition", decomposition_validate),
    ):
        paths = sorted((ROOT / "outputs/runs").glob(f"*_night_{kind}_*/manifest.json"))
        if not paths:
            check(f"{kind}_missing", lambda: False)
        else:
            source = paths[-1].parent
            check(
                f"{kind}_full_reconstruction",
                lambda source=source, validator=validator: validator(source),
            )
    from .evaluation import replay

    for run_id in (
        "20260911T072037Z_cpu_information_feasibility_v1_80dcf0df",
        "20260911T072113Z_cpu_atlas_headroom_v1_cb3ea20e",
    ):
        source = ROOT / "outputs/runs" / run_id
        check(f"historical_replay_{run_id}", lambda source=source: replay(source))
    receipt["status"] = (
        "passed" if all(c["status"] == "passed" for c in receipt["checks"]) else "failed"
    )
    receipt["supporting_files"] = [
        {"path": p.relative_to(ROOT).as_posix(), "sha256": sha256(p)}
        for directory in ("tests", "docs", "configs")
        for p in sorted((ROOT / directory).rglob("*"))
        if p.is_file() and p.suffix in {".py", ".md", ".json", ".yaml"}
    ]
    write_json(path, receipt)
    print(f"NIGHT ACCEPTANCE {path} status={receipt['status']}")
    if receipt["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    run()
