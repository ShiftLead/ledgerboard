"""The spec as one text: ``SPEC.md``'s preamble, then each file its index lists, in the index's order (TD-570)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = "## Index\n"
ENTRY = re.compile(r"^- \[`(docs/spec/[\w-]+\.md)`\]\(\1\): ", re.M)


def parts() -> list[str]:
    """Each file the index lists, by its path from the root."""
    return ENTRY.findall((ROOT / "SPEC.md").read_text(encoding="utf-8"))


def spec_text() -> str:
    preamble = (ROOT / "SPEC.md").read_text(encoding="utf-8").split(INDEX)[0]
    return preamble + "".join((ROOT / part).read_text(encoding="utf-8") for part in parts())
