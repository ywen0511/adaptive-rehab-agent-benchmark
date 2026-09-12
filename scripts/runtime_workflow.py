"""Offline preflight and gated real execution/publication. Read RUNTIME_HANDOFF first."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main():
    from rehab_benchmark.delivery import require_operation
    from rehab_benchmark.runtime_workflow import demo, execute, validate

    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["preflight", "demo", "replay", "execute", "publish"])
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    if args.operation == "preflight":
        path = ROOT / "configs/runtime_release.pending.json"
        print(
            json.dumps(
                {
                    "status": "not_released",
                    "pending": json.loads(path.read_text()),
                    "implemented": [
                        "local_transformers",
                        "subscription_cli",
                        "durable_resume",
                        "hf_verify_upload",
                    ],
                    "live_acceptance": "not_performed",
                },
                indent=2,
            )
        )
        return
    if args.run_dir is None:
        parser.error("--run-dir is required")
    if args.operation == "demo":
        import os

        if os.environ.get("REHAB_DELIVERY_SUPERVISED") != "delivery_v1":
            raise ValueError("Run demo through prepare_delivery runtime-demo supervisor")
        print(demo(args.run_dir))
    elif args.operation == "replay":
        print(json.dumps(validate(args.run_dir), indent=2))
    elif args.operation == "execute":
        require_operation("live_execution")  # before reading deployment config/credentials
        if args.config is None:
            parser.error("--config required")
        config = json.loads(args.config.read_text())
        from rehab_benchmark.transports import LocalTransformers, SubscriptionCLI

        if config["backend_type"] == "local_transformers":
            backend = LocalTransformers(config["backend"])
        elif config["backend_type"] == "subscription_cli":
            import tempfile

            backend = SubscriptionCLI(
                config["backend"],
                lambda: Path(tempfile.mkdtemp(dir=config["isolated_workspace_parent"])),
            )
        else:
            raise ValueError("Unsupported backend; no API fallback")
        worlds = json.loads(Path(config["worlds_file"]).read_text())
        print(execute(args.run_dir, worlds, backend, config["limits"], stage=config["stage"]))
    else:
        require_operation("upload")
        from rehab_benchmark.publication import HuggingFaceStore, publish_verified

        if args.config is None:
            parser.error("--config required")
        config = json.loads(args.config.read_text())
        print(
            json.dumps(
                publish_verified(
                    args.run_dir,
                    config["repo_id"],
                    "runs/" + args.run_dir.name,
                    HuggingFaceStore(),
                    Path(config["receipt_path"]),
                    config["verified_free_bytes"],
                    validate,
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
