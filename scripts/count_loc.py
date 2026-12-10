"""Count genuine source and test lines of code across RetailMind."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDE_DIRS = {".venv", "node_modules", "dist", "__pycache__", ".git", "ml_artifacts", "migrations", ".pytest_cache"}
SOURCE_EXTS = {".py", ".ts", ".tsx", ".css", ".yml", ".yaml", ".Dockerfile"}


def count_lines(path: Path) -> int:
    try:
        return sum(1 for line in path.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip())
    except OSError:
        return 0


def main():
    backend_src = 0
    backend_test = 0
    frontend_src = 0
    frontend_test = 0

    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        if p.suffix not in SOURCE_EXTS and p.name not in ("Dockerfile",):
            continue
        lines = count_lines(p)
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith("backend/tests/"):
            backend_test += lines
        elif rel.startswith("backend/"):
            backend_src += lines
        elif rel.startswith("frontend/src/test/"):
            frontend_test += lines
        elif rel.startswith("frontend/"):
            frontend_src += lines

    total_src = backend_src + frontend_src
    total_test = backend_test + frontend_test
    print(f"Backend source LOC (non-empty): {backend_src}")
    print(f"Backend test LOC (non-empty):   {backend_test}")
    print(f"Frontend source LOC (non-empty): {frontend_src}")
    print(f"Frontend test LOC (non-empty):   {frontend_test}")
    print(f"Total genuine source LOC:        {total_src}")
    print(f"Total genuine test LOC:          {total_test}")
    print(f"Combined LOC:                    {total_src + total_test}")


if __name__ == "__main__":
    main()
