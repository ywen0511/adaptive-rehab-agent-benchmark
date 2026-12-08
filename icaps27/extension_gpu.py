"""Prepare, verify, reduce and package the H1/K2 extension on the GPU host."""

import argparse
import csv
import gzip
import os
import shutil
import tarfile
from pathlib import Path

import numpy as np

from followup24.live_release import ALLOWED_MODELS
from icaps27 import gpu_worker as gw
from icaps27 import reviewers
from icaps27.extension import evaluate
from icaps27.analysis import boot_index, journal_rows, summarize
from icaps27.extension import (
    BASELINE,
    REPORT,
    RUN,
    TOL,
    dump,
    freeze,
    gpu_plan,
    pop,
    read,
    sha,
    write_csv,
)


def prepare_host(run):
    # The original cluster's archived, restricted prior is authoritative when available.
    freeze(run)
    origin = os.environ.get("BASELINE_POPULATION")
    path = run / "private/population.json"
    data = read(path)
    expected = read(BASELINE / "split_manifest.json")["prior_digest"]
    if origin:
        archived = read(Path(origin))
        if (
            pop.digest(archived["priors"]) != expected
            or archived["test_keys"] != data["original_keys"]
        ):
            raise ValueError("Archived population not the original run")
        data["priors"] = archived["priors"]
        dump(path, data)
    cert = read(run / "summary/cohort.json")
    ref = read(REPORT / "cohort.json")
    for name in (
        "original",
        "extension",
        "development",
        "run_ids",
        "input_manifest",
        "settings_sha256",
    ):
        if cert[name] != ref[name]:
            raise ValueError(f"Frozen identity mismatch: {name}")
    if pop.digest(data["priors"]) != expected:
        raise ValueError(
            "Node did not reproduce original prior. Set BASELINE_POPULATION to the producing run's private/population.json."
        )
    shutil.copyfile(REPORT / "frozen_settings.json", run / "summary/frozen_settings.json")
    gpu_plan(run)
    current = read(run / "summary/gpu_freeze.json")
    # Reconstruct independently on this machine before the model is queried.
    if current != read(REPORT / "gpu_freeze.json"):
        raise ValueError(
            "GPU plan differs from the published freeze; inspect case/selection differences before dispatch"
        )
    cert["effective_prior_digest"] = pop.digest(data["priors"])
    dump(run / "summary/host_freeze.json", cert)
    print("READY:", current)


def compare_cpu(reference, native, tolerance=1e-7):
    def load_cells(path):
        with path.open() as stream:
            rows = {}
            for row in csv.DictReader(stream):
                key = tuple(row.pop(field) for field in ("case", "depth", "calls"))
                if key in rows:
                    raise ValueError(f"Duplicate CPU result {key}")
                rows[key] = row
            return rows

    left, right = load_cells(reference), load_cells(native)
    if left.keys() != right.keys():
        raise ValueError("CPU panel membership changed")
    maximum, comparisons, mismatches = 0.0, 0, []
    for key, row in left.items():
        if row.keys() != right[key].keys():
            raise ValueError(f"Different CPU columns for {key}")
        for name, value in row.items():
            other = right[key][name]
            if value == other == "":
                continue
            err = abs(float(value) - float(other))
            if not np.isfinite(err) or err > tolerance:
                mismatches.append(dict(cell=key, metric=name, local=value, native=other))
            maximum = max(maximum, err)
            comparisons += 1
    return dict(
        cells=len(left),
        comparisons=comparisons,
        absolute_tolerance=tolerance,
        maximum_difference=maximum,
        mismatches=mismatches,
        passed=not mismatches,
    )


def crosscheck(run):
    evaluate(run)
    summary = run / "summary"
    result = {
        panel: compare_cpu(REPORT / (panel + "_cells.csv"), summary / (panel + "_cells.csv"))
        for panel in ("original32", "extension153")
    }
    dump(summary / "host_cpu_comparison.json", result)
    if not all(r["passed"] for r in result.values()):
        raise ValueError(
            "Native CPU replay differs. Inspect host_cpu_comparison.json before publication."
        )


def strict_reduce(run):
    st = gw.Study(run)
    cases = sorted(st.key_of)
    plan = st.plan
    assert len(cases) == 153 and st.H == 1 and st.K == 2
    arms = plan["arms"]
    eps, common, stats = [], [], {}
    sdir = run / "summary"
    idx = boot_index(len(cases))
    for model, rev in ALLOWED_MODELS.items():
        folder = run / "gpu" / gw.safe(model)
        seen_cases = set()
        local = []
        for sh in sorted(folder.glob("shard*")):
            ident = read(sh / "identity.json")
            done = read(sh / "done.json")
            for name, value in st.identity().items():
                assert ident[name] == value
            assert ident["model"] == model and ident["revision"] == rev and ident["arms"] == arms
            subset = set(ident["cases"])
            assert not seen_cases.intersection(subset)
            seen_cases.update(subset)
            _, jr = journal_rows(sh / "journal.sqlite")
            assert len(jr) == len({r["id"] for r in jr}) == done["journal_attempts"]
            assert all(r["state"] == "response_saved" and r["reply"] is not None for r in jr)
            replies = {r["id"]: r["reply"] for r in jr}
            request_hashes = {r["id"]: reviewers.request_sha(r["request"]) for r in jr}
            rows = gw.read_steps(sh / "steps.jsonl")
            by = {r["id"]: r for r in rows}
            assert len(rows) == len(by) == done["steps"] == len(subset) * len(arms) * 16
            static = gw.static_requests(st, subset)
            assert done["static_requests"] == len(static)
            for rid, (request, _) in static.items():
                assert reviewers.request_sha(request) == request_hashes[rid], rid
            expected = set(static)
            for cid in sorted(subset):
                key = st.key_of[cid]
                c = st.cases[key]
                ht = st.tabs[key][1]
                v0 = c.rollout(c.follow(ht["policy"]))
                for arm in arms:
                    ep = gw.Episode(st, cid, arm)
                    actions = []
                    ncall = 0
                    for t in range(16):
                        record, base, call, forced, score, margin = ep.decide()
                        rid = ep.rid(t)
                        reply = replies[rid] if call else None
                        if call:
                            expected.add(rid)
                            request = reviewers.request(
                                record, ep.view, st.ctx(cid), base, True, ep.e.initialization
                            )
                            assert reviewers.request_sha(request) == request_hashes[rid], rid
                        actual = ep.apply(record, base, call, forced, score, margin, reply)
                        saved = by[rid]
                        for field in (
                            "id",
                            "record_sha256",
                            "budget_before",
                            "base_units",
                            "call",
                            "executed_units",
                            "source",
                        ):
                            assert actual[field] == saved[field], (rid, field)
                        assert abs(actual["outcome"] - saved["outcome"]) < 1e-10
                        actions.append(c.units.index(actual["executed_units"]))
                        ncall += call
                    assert ncall == 2
                    local.append(
                        dict(
                            case=cid,
                            model=model,
                            arm=arm,
                            gain=(c.rollout(actions) - v0) * 1000,
                            calls=ncall,
                        )
                    )
                for item in (x for x in plan["common_states"] if x["case"] == cid):
                    t = item["visit"]
                    r = st.base_records(cid)[t]
                    q = c.qstar(t, r.remaining_budget_units)
                    j = item["base_index"]
                    u = c.units[j]
                    for label, rid in (
                        ("advised", f"a/{cid}/{t:02d}/json/j{j}"),
                        ("unaided", f"u/{cid}/{t:02d}/json"),
                    ):
                        a, source, _, _ = reviewers.resolve(r, replies[rid], u)
                        delta = float(q[c.units.index(a)] - q[j]) * 1000
                        common.append(
                            dict(
                                case=cid,
                                visit=t + 1,
                                model=model,
                                query=label,
                                fixed=item["fixed"],
                                state=item["state"],
                                changed=a != u,
                                source=source,
                                delta=delta,
                                better=delta > TOL,
                                harm=delta < -TOL,
                                recovery=max(0, delta),
                                damage=max(0, -delta),
                            )
                        )
            assert set(replies) == expected
        assert seen_cases == set(cases)
        eps += local
        v = {
            arm: np.array(
                [r["gain"] for r in sorted(local, key=lambda r: r["case"]) if r["arm"] == arm]
            )
            for arm in arms
        }
        stats[model] = {arm: summarize(vals, idx) for arm, vals in v.items()}
        stats[model]["state_minus_fixed"] = summarize(v["json_state"] - v["json_fixed"], idx)
        classical = {
            r["case"]: r
            for r in csv.DictReader(
                (
                    (sdir if (sdir / "extension153_cells.csv").exists() else REPORT)
                    / "extension153_cells.csv"
                ).open()
            )
            if r["depth"] == "1" and r["calls"] == "2"
        }
        for arm, col in (("json_fixed", "fixed_gain"), ("json_state", "state_gain")):
            stats[model][arm + "_minus_P8"] = summarize(
                v[arm] - np.array([float(classical[k][col]) for k in cases]), idx
            )
    for arm in arms:
        arrays = [
            [
                r["gain"]
                for r in sorted(eps, key=lambda x: x["case"])
                if r["arm"] == arm and r["model"] == m
            ]
            for m in ALLOWED_MODELS
        ]
        stats["Qwen_minus_Llama_" + arm] = summarize(np.asarray(arrays[0]) - arrays[1], idx)
    for model in ALLOWED_MODELS:
        for label in ("advised", "unaided"):
            for selector in ("fixed", "state"):
                panel = [
                    r for r in common if r["model"] == model and r["query"] == label and r[selector]
                ]
                assert len(panel) == 2 * len(cases)
                for field in ("changed", "better", "harm", "delta", "recovery", "damage"):
                    v = [np.mean([r[field] for r in panel if r["case"] == cid]) for cid in cases]
                    stats[f"{model}/{label}/{selector}/{field}"] = summarize(v, idx)
    write_csv(sdir / "gpu_episodes.csv", eps)
    write_csv(sdir / "gpu_common.csv", common)
    dump(sdir / "gpu_results.json", stats)
    dump(
        sdir / "extension_seal.json",
        dict(
            verified=True,
            models=list(ALLOWED_MODELS),
            cases=len(cases),
            episodes=len(eps),
            common_rows=len(common),
            paired_draws=10000,
            seed=20271208,
            gpu_plan=sha(run / "private/gpu_plan.json"),
        ),
    )


def package(run, report, assets):
    if read(run / "summary/extension_seal.json")["verified"] is not True:
        raise ValueError("Incomplete run")
    report.mkdir(parents=True, exist_ok=True)
    assets.mkdir(parents=True, exist_ok=True)
    for name in (
        "host_cpu_comparison.json",
        "host_freeze.json",
        "gpu_freeze.json",
        "gpu_results.json",
        "gpu_episodes.csv",
        "gpu_common.csv",
        "extension_seal.json",
    ):
        shutil.copy2(run / "summary" / name, report / name)
    shutil.copy2(run / "summary/frozen_settings.json", assets / "trigger-checkpoint.json")
    # Export a restorable response ledger without filled clinical prompts or source keys.
    from icaps27.package import gz_lines, sanitized_journals, scan

    gz_lines(assets / "reviewer-journals.jsonl.gz", sanitized_journals(run))
    cfg = read(run / "private/gpu_plan.json")
    dump(
        assets / "schedule-and-replay.json",
        dict(
            model_revisions=ALLOWED_MODELS,
            decoding_seed=0,
            bootstrap_seed=20271208,
            seed_rule="followup24.permissions.typed_seed('icaps27', 'env', original case key)",
            case_order=read(run / "summary/cohort.json")["run_ids"],
            fixed_visits=[1, 2],
            templates=reviewers.template_text(),
            selection=[
                {k: r[k] for k in ("case", "visit", "fixed", "state")} for r in cfg["common_states"]
            ],
            visit_index="zero-based in selection and worker traces; one-based in plotted visit numbers",
            native_prior=read(run / "summary/host_freeze.json")["effective_prior_digest"],
        ),
    )
    for model in ALLOWED_MODELS:
        modeldir = run / "gpu" / gw.safe(model)
        with gzip.open(assets / (gw.safe(model) + "-steps.jsonl.gz"), "wt") as f:
            for path in sorted(modeldir.glob("shard*/steps.jsonl")):
                with path.open() as stream:
                    shutil.copyfileobj(stream, f)
        with tarfile.open(assets / (gw.safe(model) + "-workers.tar.gz"), "w:gz") as ar:
            for path in sorted(modeldir.glob("shard*/*.json")):
                ar.add(path, arcname=path.relative_to(modeldir))
    # Small CPU sources are versioned on Git; include them in the Release for standalone reuse.
    with tarfile.open(assets / "cpu-results.tar.gz", "w:gz") as ar:
        ar.add(REPORT, arcname="cpu")
    with tarfile.open(assets / "gpu-results.tar.gz", "w:gz") as ar:
        for name in (
            "gpu_freeze.json",
            "gpu_results.json",
            "gpu_episodes.csv",
            "gpu_common.csv",
            "extension_seal.json",
        ):
            ar.add(report / name, arcname=name)
    expected = {
        "trigger-checkpoint.json",
        "reviewer-journals.jsonl.gz",
        "schedule-and-replay.json",
        "cpu-results.tar.gz",
        "gpu-results.tar.gz",
    }
    expected.update(
        gw.safe(m) + suffix
        for m in ALLOWED_MODELS
        for suffix in ("-workers.tar.gz", "-steps.jsonl.gz")
    )
    with tarfile.open(assets / "host-run-records.tar.gz", "w:gz") as ar:
        for p in sorted((run / "private/models").glob("*.json")):
            ar.add(p, arcname="model-manifests/" + p.name)
        for p in sorted((run / "gpu/logs").glob("*.log")):
            ar.add(p, arcname="worker-logs/" + p.name)
        for name in (
            "host_cpu_comparison.json",
            "host_freeze.json",
            "original32_cells.csv",
            "extension153_cells.csv",
        ):
            ar.add(run / "summary" / name, arcname="native-cpu/" + name)
    expected.add("host-run-records.tar.gz")
    extra = report / "EXTRA_RELEASE_FILES"
    if extra.exists():
        for name in extra.read_text().splitlines():
            if not name or Path(name).name != name or name.startswith("."):
                raise ValueError("Expected a flat asset filename")
            expected.add(name)
    files = sorted(assets / name for name in expected)
    if any(f.is_symlink() or not f.is_file() for f in files):
        raise ValueError("Missing or symlinked Release asset")
    population = pop.load_restricted(run / "private/population.json")
    forbidden = set(population["dev_keys"] + population["test_keys"] + population["original_keys"])
    forbidden.update(ep.patient_cluster for ep in population["episode_objects"].values())
    forbidden.update(("atlas" + "_patient_", "atlas" + "_0"))
    problems = scan(files + [p for p in report.rglob("*") if p.is_file()], forbidden)
    if problems:
        raise ValueError(f"Review flagged export records before publishing: {problems}")
    (report / "RELEASE_FILES").write_text("".join(f.name + "\n" for f in files))
    (report / "RELEASE_SHA256SUMS").write_text(
        "".join(sha(f) + "  " + f.name + "\n" for f in files)
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["prepare", "crosscheck", "reduce", "package"])
    p.add_argument("--run", type=Path, default=RUN)
    p.add_argument("--report", type=Path)
    p.add_argument("--assets", type=Path)
    a = p.parse_args()
    if a.stage == "prepare":
        prepare_host(a.run)
    elif a.stage == "crosscheck":
        crosscheck(a.run)
    elif a.stage == "reduce":
        strict_reduce(a.run)
    elif a.report is not None and a.assets is not None:
        package(a.run, a.report, a.assets)
    else:
        p.error("package requires --assets and --report")
