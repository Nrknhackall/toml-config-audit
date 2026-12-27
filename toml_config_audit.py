"""Value-sanitized TOML syntax auditor built on tomllib."""
from __future__ import annotations
import argparse
import json
import re
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

POSITION_RE = re.compile(r"at line (\d+), column (\d+)")

@dataclass
class Issue:
    code: str
    line: int | None = None
    column: int | None = None

@dataclass
class Report:
    path: str
    valid: bool
    issues: list[Issue]

def audit_bytes(data: bytes, path: str = "<input>") -> Report:
    try:
        tomllib.loads(data.decode("utf-8-sig", errors="strict"))
    except UnicodeDecodeError:
        return Report(path, False, [Issue("invalid_utf8")])
    except RecursionError:
        return Report(path, False, [Issue("parser_limit")])
    except tomllib.TOMLDecodeError as exc:
        message = str(exc).lower()
        code = "duplicate_declaration" if ("cannot overwrite" in message or "already exists" in message or "cannot declare" in message) else "invalid_toml"
        match = POSITION_RE.search(message)
        line = int(match.group(1)) if match else None
        column = int(match.group(2)) if match else None
        return Report(path, False, [Issue(code, line, column)])
    return Report(path, True, [])

def audit_file(path: Path) -> Report:
    return audit_bytes(path.read_bytes(), str(path))

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Validate TOML syntax without echoing parser errors or values.")
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        report = audit_file(args.file)
    except OSError as exc:
        print(f"error: cannot read input ({exc.__class__.__name__})", file=sys.stderr)
        return 2
    print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    return 0 if report.valid else 1

if __name__ == "__main__":
    raise SystemExit(main())
