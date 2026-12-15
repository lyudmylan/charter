"""The record of a build for a test: a fixture of the kind `container` writes `image.json` into the folder of its
person, as `charter-container build` does after a build that ends with exit code 0, so a step starts. Not a test file.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "charter" / "scripts"))
import charter_container as ccont  # noqa: E402


def write(contract: Path) -> None:
    """The record of a build for the contract of a person; the kind sandbox-runtime has no image and no record."""
    try:
        isolation = ccont.isolation_of(contract)
    except ccont.Refused:       # a contract that a test makes invalid on purpose has no build
        return
    if isolation.kind == ccont.KIND_CONTAINER:
        ccont.record_build(contract.resolve().parent, isolation)
