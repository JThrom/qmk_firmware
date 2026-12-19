#!/usr/bin/env python3
"""Report and guard explicit persistence paths in the Sofle Pico VIA profile."""

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
KEYBOARD = ROOT / "keyboards/sofle_pico"
KEYMAP = KEYBOARD / "keymaps/baseline_via"


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    keymap_source = (KEYMAP / "keymap.c").read_text(encoding="utf-8")
    rules = (KEYMAP / "rules.mk").read_text(encoding="utf-8")
    config = (KEYBOARD / "config.h").read_text(encoding="utf-8")
    keyboard = json.loads((KEYBOARD / "keyboard.json").read_text(encoding="utf-8"))

    persistent_layer_calls = re.findall(
        r"\bset_single_persistent_default_layer\s*\(\s*([A-Za-z_]\w*)\s*\)\s*;",
        keymap_source,
    )
    require(
        persistent_layer_calls == ["_QWERTY", "_COLEMAK"],
        "baseline_via persistent default-layer calls changed; review and update the storage allowlist",
    )

    direct_write_calls = re.findall(
        r"\b(?:eeprom_(?:write|update)\w*|eeconfig_update_\w*|"
        r"dynamic_keymap_(?:set|reset)\w*)\s*\(",
        keymap_source,
    )
    require(
        not direct_write_calls,
        "baseline_via keymap now calls EEPROM/NVM APIs directly: " + ", ".join(direct_write_calls),
    )

    expected_features = {
        "VIA_ENABLE": "yes",
        "ENCODER_MAP_ENABLE": "yes",
        "DYNAMIC_TAPPING_TERM_ENABLE": "yes",
        "WPM_ENABLE": "yes",
    }
    for feature, value in expected_features.items():
        require(
            re.search(rf"^\s*{feature}\s*=\s*{value}\s*$", rules, re.MULTILINE),
            f"expected {feature} = {value} in baseline_via/rules.mk",
        )

    require(
        re.search(r"^\s*#\s*define\s+EE_HANDS\b", config, re.MULTILINE),
        "EE_HANDS storage path is no longer declared in the keyboard config",
    )
    require(keyboard["features"].get("bootmagic") is True, "expected Bootmagic feature changed")
    require(keyboard["features"].get("rgb_matrix") is True, "expected RGB Matrix feature changed")

    magic_toggles = len(re.findall(r"\bCG_TOGG\b", keymap_source))
    require(magic_toggles == 2, f"expected two reviewed CG_TOGG keys, found {magic_toggles}")

    report = {
        "schema_version": 1,
        "keyboard": "sofle_pico",
        "profile": "baseline_via",
        "keymap_direct_write_api_calls": len(direct_write_calls),
        "explicit_persistent_default_layers": persistent_layer_calls,
        "feature_storage_paths": {
            "ee_hands": "persistent handedness configuration",
            "via": "persistent dynamic keymaps, encoder mappings, and user macros",
            "cg_togg": f"{magic_toggles} mapped keys; persists packed keymap_config through QMK Magic",
            "layout_options": "VIA-persistent field; policy decision pending",
            "rgb_matrix": "enabled; VIA save and RGB keycodes can persist settings",
            "bootmagic": "enabled; startup reset path must be excluded from the work profile",
            "dynamic_tapping_term": "enabled; RAM-only adjustment",
            "wpm": "enabled; RAM-only aggregate",
        },
        "scope_note": "Static keymap/feature inventory only; not a linked call-graph or physical flash-write proof.",
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
