"""Project audio mix delegating to core/mix.py procedural mechanical foley + -14 LUFS master builder."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(WORKSPACE, "core"))
from mix import build_short_mix  # noqa: E402

if __name__ == "__main__":
    build_short_mix(HERE)
