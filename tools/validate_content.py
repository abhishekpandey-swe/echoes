from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running from repo root without installation.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from echoes_core.content import ContentError, load_city_pack, validate_pack  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate an Echoes city content pack")
    parser.add_argument("pack_dir", help="Path to city pack directory")
    args = parser.parse_args(argv)

    try:
        pack = load_city_pack(args.pack_dir)
    except ContentError as e:
        print(f"INVALID: {args.pack_dir}")
        print(f"- {e}")
        return 1

    errors = validate_pack(pack)
    if errors:
        print(f"INVALID: {args.pack_dir}")
        for err in errors:
            print(f"- {err}")
        return 1

    print(f"OK: {args.pack_dir}")
    print(f"Locations: {len(pack.get('locations', []))}")
    print(f"Echoes: {len(pack.get('echoes', []))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
