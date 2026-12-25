"""Read listings.js. Shared by the other two scripts."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path=ROOT / "listings.js"):
    text = Path(path).read_text(encoding="utf-8")
    start = text.index("[", text.index("window.LISTINGS"))
    return json.loads(text[start:text.rindex("]") + 1])
