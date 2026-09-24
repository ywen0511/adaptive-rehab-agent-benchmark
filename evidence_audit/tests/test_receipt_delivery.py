"""Synthetic large-receipt and layout controls, never empirical paper acceptance."""

import argparse
import csv
import json
from pathlib import Path

import pytest

from evidence_audit import default_swap_figure as figure
from evidence_audit import evidence_bundle as bundle
from evidence_audit.tests.test_artifact_acceptance import material as base_material
from harness_attr import figures as historical
from scripts import replay_evidence


@pytest.fixture
def material(tmp_path, monkeypatch):
    return base_material.__wrapped__(tmp_path, monkeypatch)


def sized_json(path, size):
    header, tail = b'{"fixture":"synthetic_size_test","padding":"', b'"}'
    path.write_bytes(header + b"x" * (size - len(header) - len(tail)) + tail)


def test_reported_size_roundtrip_and_small_controls(material, tmp_path):
    root, selection = material
    receipt = root / "aggregate_acceptance.json"
    sized_json(receipt, 9_785_830)
    before = bundle.digest(receipt)
    with pytest.raises(ValueError, match="control file exceeds 8 MiB"):
        bundle.read_json(receipt)
    result = bundle.build(root, selection, root)
    assert result["json_read_limits_bytes"] == {
        "control": 8 * 1024**2,
        "role_receipt": 16 * 1024**2,
    }
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(result))
    checked = bundle.validate(root, manifest, bundle.digest(manifest))
    assert checked["status"] == "listed_bytes_verified_not_semantic_acceptance"
    assert bundle.digest(receipt) == before
    assert checked["provenance_verification"] == "declared_only_not_runtime_authentication"


def test_exact_limit_and_limit_plus_one(tmp_path):
    path = tmp_path / "boundary.json"
    sized_json(path, bundle.ROLE_RECEIPT_JSON_BYTES)
    assert bundle.read_json(path, role_receipt=True)["fixture"] == "synthetic_size_test"
    with path.open("ab") as f:
        f.write(b" ")
    with pytest.raises(ValueError, match="role receipt exceeds 16 MiB"):
        bundle.read_json(path, role_receipt=True)


@pytest.mark.parametrize(
    "content",
    [
        b'{"x":1,"x":2}',
        b'{"x":NaN}',
        b'{"x":1e999}',
        b'{"x":-1e999}',
        b"{} trailing",
        b"[",
        b"\xff",
        b"[" * 2000 + b"0" + b"]" * 2000,
    ],
    ids=[
        "duplicate",
        "nan",
        "overflow",
        "negative_overflow",
        "trailing",
        "incomplete",
        "encoding",
        "depth",
    ],
)
def test_large_receipt_parser_remains_strict(tmp_path, content):
    path = tmp_path / "bad.json"
    path.write_bytes(content)
    with pytest.raises(ValueError):
        bundle.read_json(path, role_receipt=True)


def test_large_secret_is_refused(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"padding": "x" * (9 * 1024**2), "fake": "hf_" + "A" * 30}))
    with pytest.raises(ValueError, match="Credential-shaped"):
        bundle.read_json(path, role_receipt=True)


def test_nesting_scan_ignores_escaped_strings(tmp_path):
    path = tmp_path / "string.json"
    value = {"text": ("[{" * 200) + '\\"literal' + ("}]" * 200)}
    path.write_text(json.dumps(value))
    assert bundle.read_json(path, role_receipt=True) == value


def test_limitations_are_not_placeholder_metadata(material):
    root, selection = material
    selection["generation_source"]["basis"] = (
        "Declared commit; runtime source state is unknown and not authenticated"
    )
    assert (
        bundle.build(root, selection, root)["provenance_verification"]
        == "declared_only_not_runtime_authentication"
    )
    selection["generation_source"]["basis"] = "<unknown>"
    with pytest.raises(ValueError, match="explicit"):
        bundle.build(root, selection, root)


def test_role_bound_source_files_are_never_executed(material, tmp_path):
    root, selection = material
    (root / "old_finalizer.py").write_text("raise RuntimeError('must never execute')\n")
    (root / "paper/main.bbl").write_text("bibliography fixture")
    selection["artifacts"] += [
        dict(path="old_finalizer.py", role="other_evidence"),
        dict(path="paper/main.bbl", role="paper_source"),
    ]
    result = bundle.build(root, selection, root)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(result))
    assert bundle.validate(root, manifest, bundle.digest(manifest))["files"] == 10
    selection["artifacts"][-2]["role"] = "paper_source"
    with pytest.raises(ValueError, match="Unsupported"):
        bundle.build(root, selection, root)


@pytest.fixture
def summary(tmp_path):
    source = tmp_path / "input/closed_loop_summary.csv"
    source.parent.mkdir()
    with source.open("w") as f:
        writer = csv.DictWriter(
            f, fieldnames=["model_id", "condition", "agent", "view", "measured_regret"]
        )
        writer.writeheader()
        for i, model in enumerate(figure.MODELS):
            for j, default in enumerate(figure.DEFAULTS):
                writer.writerow(
                    dict(
                        model_id=model,
                        condition="nolist_free_" + default,
                        agent="direct",
                        view="json",
                        measured_regret=[
                            0.00003 * (i + 1),
                            0.0001 * (i + 1),
                            0.007 + i * 0.0005,
                            0.1 + i * 0.00001,
                        ][j],
                    )
                )
    return source


def test_plot_coordinates_equal_historical_generator(summary, monkeypatch, tmp_path):
    captured = []

    def capture(fig, *args, **kwargs):
        captured.extend([list(line.get_ydata()) for line in fig.axes[0].lines])

    monkeypatch.setattr(historical.plt.Figure, "savefig", capture)
    historical.fig_default_swap(summary.parent, tmp_path)
    series = figure.coordinates(summary)
    assert [r["y"] for r in series] == captured
    fig, ax = figure.draw(series, synthetic=True)
    try:
        assert [list(line.get_ydata()) for line in ax.lines] == captured
        assert len(ax.lines) == 9 and not ax.texts  # No direct endpoint annotations.
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        boxes = [t.get_window_extent(renderer) for t in ax.get_legend().get_texts()]
        assert len(boxes) == 9
        assert all(not a.overlaps(b) for i, a in enumerate(boxes) for b in boxes[i + 1 :])
        assert (
            not ax.get_legend().get_window_extent(renderer).overlaps(ax.get_window_extent(renderer))
        )
        assert (
            not ax.get_legend()
            .get_window_extent(renderer)
            .overlaps(ax.xaxis.label.get_window_extent(renderer))
        )
    finally:
        figure.plt.close(fig)


@pytest.mark.parametrize("mode", ["missing", "duplicate", "nonfinite", "zero", "unknown"])
def test_figure_does_not_silently_drop_series(summary, mode):
    data = historical.rows(summary)
    if mode == "missing":
        data.pop()
    elif mode == "duplicate":
        data.append(data[0])
    elif mode == "unknown":
        data[0]["model_id"] = "not_planned"
    else:
        data[0]["measured_regret"] = "nan" if mode == "nonfinite" else "0"
    with summary.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    with pytest.raises(ValueError):
        figure.coordinates(summary)


def test_layout_launcher_and_missing_input_receipt(tmp_path):
    a = argparse.Namespace(tool="figure-layout", report_dir=Path("report"))
    assert replay_evidence.task_arguments(a, Path("out"))[-1] == "out/figure_candidate"
    a.report_dir = None
    with pytest.raises(ValueError, match="report-dir"):
        replay_evidence.task_arguments(a, Path("out"))
    out = tmp_path / "candidate"
    assert figure.main(["--report", str(tmp_path / "missing"), "--out-dir", str(out)]) == 1
    assert json.loads((out / "receipt.json").read_text())["status"] == "failed"
    with pytest.raises(FileExistsError):
        figure.main(["--report", str(tmp_path / "missing"), "--out-dir", str(out)])
