"""Run one sample, or sample on the period forever."""

import json
import sys
from pathlib import Path

from sampler.cli import select_mode
from sampler.run import run_forever, run_once

CONFIG = Path(__file__).resolve().parents[1] / "configs.yaml"


def main(argv: list[str] | None = None) -> None:
    mode = select_mode(sys.argv[1:] if argv is None else argv)
    if mode == "forever":
        run_forever(CONFIG)
        return
    payload = run_once(CONFIG)
    json.dump(payload, sys.stdout)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
