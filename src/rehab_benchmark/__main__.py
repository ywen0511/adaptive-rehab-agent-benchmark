"""Checkout-local commands without an installed console-script wrapper."""

import sys

from . import cli

commands = {
    "verify": cli.verify,
    "evaluate": cli.evaluate,
    "replay": cli.replay,
    "publish": cli.publish,
}
if len(sys.argv) < 2 or sys.argv[1] not in commands:
    raise SystemExit("Usage: python -m rehab_benchmark {verify|evaluate|replay|publish} ...")
command = commands[sys.argv.pop(1)]
command()
