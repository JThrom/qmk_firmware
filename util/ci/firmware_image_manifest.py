#!/usr/bin/env python3
"""Create a checksum manifest for a QMK linker-bounded firmware image."""

import argparse
import hashlib
import json
import re
from pathlib import Path


_FLASH_SYMBOL = re.compile(
    r"^\s*(0x[0-9a-fA-F]+)\s+(__flash_binary_start|__flash_binary_end)\s*=\s*\.\s*$"
)


def parse_flash_bounds(linker_map):
    symbols = {}
    for line in linker_map.splitlines():
        match = _FLASH_SYMBOL.match(line)
        if not match:
            continue
        address, name = match.groups()
        if name in symbols:
            raise ValueError(f"duplicate linker symbol: {name}")
        symbols[name] = int(address, 16)

    missing = {"__flash_binary_start", "__flash_binary_end"} - symbols.keys()
    if missing:
        raise ValueError(f"missing linker symbol(s): {', '.join(sorted(missing))}")

    start = symbols["__flash_binary_start"]
    end = symbols["__flash_binary_end"]
    if end <= start:
        raise ValueError("flash end must be greater than flash start")
    return start, end


def create_manifest(side, linker_map, raw_bin, raw_bin_name, mutable_start, uf2=None, uf2_name=None):
    if side not in {"LH", "RH"}:
        raise ValueError("side must be LH or RH")

    start, end = parse_flash_bounds(linker_map)
    if mutable_start <= start:
        raise ValueError("mutable storage must start after the firmware image start")
    if end > mutable_start:
        raise ValueError("firmware image overlaps mutable flash storage")
    image_size = len(raw_bin)
    if image_size != end - start:
        raise ValueError(
            f"raw .bin size ({image_size}) does not match linker range ({end - start})"
        )

    manifest = {
        "schema_version": 1,
        "keyboard": "sofle_pico",
        "side": side,
        "executable_flash": {
            "start": f"0x{start:08x}",
            "end_exclusive": f"0x{end:08x}",
            "size_bytes": image_size,
        },
        "mutable_storage_start": f"0x{mutable_start:08x}",
        "raw_bin": {
            "file": raw_bin_name,
            "size_bytes": image_size,
            "sha256": hashlib.sha256(raw_bin).hexdigest(),
        },
    }

    if uf2 is not None:
        if not uf2_name:
            raise ValueError("uf2_name is required when a UF2 is provided")
        manifest["uf2"] = {
            "file": uf2_name,
            "size_bytes": len(uf2),
            "sha256": hashlib.sha256(uf2).hexdigest(),
        }

    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--side", choices=("LH", "RH"), required=True)
    parser.add_argument("--map", dest="map_path", type=Path, required=True)
    parser.add_argument("--bin", dest="bin_path", type=Path, required=True)
    parser.add_argument(
        "--mutable-start",
        type=lambda address: int(address, 0),
        required=True,
        help="first flash address reserved for mutable storage, such as VIA EEPROM",
    )
    parser.add_argument("--uf2", dest="uf2_path", type=Path)
    args = parser.parse_args()

    try:
        linker_map = args.map_path.read_text(encoding="utf-8")
        raw_bin = args.bin_path.read_bytes()
        uf2 = args.uf2_path.read_bytes() if args.uf2_path else None
        manifest = create_manifest(
            side=args.side,
            linker_map=linker_map,
            raw_bin=raw_bin,
            raw_bin_name=args.bin_path.name,
            mutable_start=args.mutable_start,
            uf2=uf2,
            uf2_name=args.uf2_path.name if args.uf2_path else None,
        )
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
