import hashlib
import json

GENESIS_NOTE = "Pas de float dans le payload : les notes sont des chaînes."


def canonical_json(payload: dict) -> str:
    """Sérialisation déterministe : clés triées, sans espaces, UTF-8 non échappé."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def diploma_hash(payload: dict) -> str:
    """SHA-256 hexadécimal (64 caractères) du JSON canonique."""
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()