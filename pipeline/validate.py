"""Validate an episode JSON against the decomposition dataset and schema rules."""
import json

VALID_POSITIONS = {"left", "right", "top", "bottom", "inside"}
VALID_TYPES = {"hội ý", "hình thanh"}


def validate_episode(episode: dict, data_path: str) -> list[str]:
    """Return a list of error strings. Empty list means the episode is valid."""
    errors = []

    with open(data_path, encoding="utf-8") as f:
        decomposition = json.load(f)

    characters = episode.get("characters", [])
    if not characters:
        errors.append("Episode has no characters[]")

    for item in characters:
        char = item.get("char", "<missing>")

        for field in ("char", "pinyin", "han_viet", "meaning_vi", "mnemonic_vi", "voiceover_vi"):
            if not item.get(field):
                errors.append(f"[{char}] missing required field '{field}'")

        if item.get("type") and item["type"] not in VALID_TYPES:
            errors.append(f"[{char}] invalid type '{item.get('type')}'")

        components = item.get("components", [])
        if not components:
            errors.append(f"[{char}] has no components")

        expected = decomposition.get(char)
        if expected is None:
            errors.append(f"[{char}] not found in {data_path}; cannot verify decomposition")
        else:
            got_radicals = [c.get("radical") for c in components]
            if got_radicals != expected["components"]:
                errors.append(
                    f"[{char}] components mismatch: model said {got_radicals}, "
                    f"dataset says {expected['components']}"
                )
            if item.get("pinyin") != expected["pinyin"]:
                errors.append(
                    f"[{char}] pinyin mismatch: model said {item.get('pinyin')!r}, "
                    f"dataset says {expected['pinyin']!r}"
                )

        for comp in components:
            if comp.get("position") not in VALID_POSITIONS:
                errors.append(f"[{char}] component '{comp.get('radical')}' has invalid position '{comp.get('position')}'")

    return errors


if __name__ == "__main__":
    import sys

    episode_path, data_path = sys.argv[1], sys.argv[2]
    with open(episode_path, encoding="utf-8") as f:
        episode = json.load(f)
    errs = validate_episode(episode, data_path)
    if errs:
        print(f"{len(errs)} error(s):")
        for e in errs:
            print(f" - {e}")
        sys.exit(1)
    print("OK")
