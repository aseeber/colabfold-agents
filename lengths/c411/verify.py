"""Check the original C411 tables with the shared length calculator."""
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tracking"))
    from checkpoint import main
    main(only="C411")
