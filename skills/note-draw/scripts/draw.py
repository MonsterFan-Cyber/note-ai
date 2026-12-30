"""Command-line bridge to the bundled reference examples."""
from pathlib import Path
import sys

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
sys.path.insert(0, str(EXAMPLES))
from note_draw_examples.render import CASES, GROUPS, main, pages

if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, IndexError, OSError, UserWarning) as exc:
        sys.exit(f"note-draw: {exc}")
