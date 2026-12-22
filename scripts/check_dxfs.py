"""Check Skylark 150 production drawings without modifying them.

Run from the repository root with Python 3.10 or later.
    python -m pip install -r scripts/requirements.txt
    python scripts/check_dxfs.py
    python -m unittest discover -s scripts

This checks names and readability only. It cannot verify dimensions, machining
instructions or structural safety.
"""

import csv
import sys
from pathlib import Path

import ezdxf


def read_labels(table: Path) -> dict[str, int]:
    """Map each expected filename to its source line, independent of quantity."""
    expected = {}
    with table.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        if "Label" not in (rows.fieldnames or []):
            raise ValueError("missing Label column")
        for row in rows:
            label = (row["Label"] or "").strip()
            if not label:
                raise ValueError(f"line {rows.line_num} has a blank Label")
            expected[f"{label}.dxf"] = rows.line_num
    if not expected:
        raise ValueError("no part labels")
    return expected


def drawing_error(path: Path) -> str | None:
    try:
        if path.stat().st_size == 0:
            return "empty file"
        if len(ezdxf.readfile(path).modelspace()) == 0:
            return "empty model space"
    except (OSError, ezdxf.DXFError, ValueError) as exc:
        return f"unreadable DXF ({exc})"
    return None


def check(root: Path) -> list[str]:
    folders = sorted(p for p in root.rglob("*_cnc") if p.is_dir())
    if not folders:
        return [f"{root}: no production folders found"]

    errors = []
    for folder in folders:
        tables = list(folder.glob("*_production.csv"))
        if len(tables) != 1:
            errors.append(
                f"{folder}: expected one *_production.csv, found {len(tables)}"
            )
            continue
        table = tables[0]
        try:
            expected = read_labels(table)
        except (OSError, csv.Error, ValueError) as exc:
            errors.append(f"{table}: {exc}")
            continue

        drawings = {
            p.name: p
            for p in folder.iterdir()
            if p.suffix.lower() == ".dxf" and p.is_file()
        }
        for name, line in expected.items():
            if name not in drawings:
                errors.append(f"{table}:{line}: missing {name}")
        for name, path in sorted(drawings.items()):
            if name not in expected:
                errors.append(f"{path}: not listed in {table.name}")
            elif error := drawing_error(path):
                errors.append(f"{path}: {error}")
    return errors


if __name__ == "__main__":
    problems = check(Path("SKYLARK150"))
    if problems:
        print(*problems, sep="\n", file=sys.stderr)
        sys.exit(1)
    print("Skylark 150 production tables and DXFs passed the file checks.")
