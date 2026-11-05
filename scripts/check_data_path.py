"""Check the configured data directory without opening any dataset files."""

import json
from pathlib import Path
import sys


def main() -> int:
    project_root = Path(__file__).resolve().parent.parent
    config_path = project_root / "config.local.json"
    try:
        with config_path.open(encoding="utf-8") as config_file:
            config = json.load(config_file)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"ERROR: Cannot read {config_path}: {error}", file=sys.stderr)
        return 1

    if not isinstance(config, dict):
        print("ERROR: config.local.json must contain a JSON object.", file=sys.stderr)
        return 1
    data_root = config.get("data_root")
    if not isinstance(data_root, str) or not data_root.strip():
        print("ERROR: 'data_root' must be a non-empty string.", file=sys.stderr)
        return 1

    try:
        data_path = Path(data_root)
        if not data_path.is_absolute():
            data_path = project_root / data_path
        if not data_path.is_dir():
            print(f"ERROR: Data directory does not exist or is inaccessible: {data_path}", file=sys.stderr)
            return 1
    except (OSError, ValueError) as error:
        print(f"ERROR: Invalid or inaccessible data directory: {error}", file=sys.stderr)
        return 1

    print(f"OK: Data directory exists: {data_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
