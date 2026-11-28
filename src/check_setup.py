"""Day 1: check that the project setup is working."""
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGES = ["pandas", "requests", "python-dotenv", "pytest"]


def main() -> int:
    problems = 0
    print(f"Python: {sys.version.split()[0]}")

    in_venv = sys.prefix != sys.base_prefix
    print(f"Virtual environment active: {'yes' if in_venv else 'NO'}")
    problems += 0 if in_venv else 1

    for name in PACKAGES:
        try:
            print(f"{name}: {version(name)}")
        except PackageNotFoundError:
            print(f"{name}: MISSING")
            problems += 1

    gitignore = ROOT / ".gitignore"
    lines = gitignore.read_text(encoding="utf-8").splitlines() if gitignore.exists() else []
    protected = ".env" in lines
    print(f".env protected by .gitignore: {'yes' if protected else 'NO'}")
    problems += 0 if protected else 1

    print("Setup OK" if problems == 0 else f"Setup has {problems} problem(s)")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
