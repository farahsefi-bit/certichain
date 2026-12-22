import json
from app.core.canonical import diploma_hash


def evaluate(stored_hash: str, payload_json: str, expected_issuer: str, chain_data: dict) -> dict:
    """
    Vérifie l'intégrité d'un diplôme en comparant le hash stocké, le hash recalculé
    et les données provenant de la blockchain.
    """
    try:
        payload = json.loads(payload_json)
        computed_hash = diploma_hash(payload)
    except Exception:
        return {
            "verdict": "INVALID",
            "valid": False,
            "reason": "Impossible de lire ou de hacher les données du diplôme.",
            "checks": {
                "hash_matches_payload": False,
                "exists_on_chain": False,
                "issuer_matches": False,
                "not_revoked": False,
            },
        }

    hash_match = (computed_hash == stored_hash)
    exists = chain_data.get("exists", False)
    revoked = chain_data.get("revoked", False)
    issuer = chain_data.get("issuer", "")
    issuer_matches = bool(issuer and expected_issuer and issuer.lower() == expected_issuer.lower())

    if not exists:
        verdict = "INVALID"
        reason = "Diplôme absent de la blockchain."
    elif not hash_match:
        verdict = "INVALID"
        reason = "Le contenu du diplôme a été modifié (hash différent)."
    elif not issuer_matches:
        verdict = "INVALID"
        reason = "L'émetteur sur la blockchain ne correspond pas."
    elif revoked:
        verdict = "REVOKED"
        reason = "Ce diplôme a été révoqué."
    else:
        verdict = "VALID"
        reason = "Diplôme authentique et valide."

    return {
        "verdict": verdict,
        "valid": verdict == "VALID",
        "reason": reason,
        "hash_match": hash_match,
        "computed_hash": computed_hash,
        "stored_hash": stored_hash,
        "revoked": revoked,
        "checks": {
            "hash_matches_payload": hash_match,
            "exists_on_chain": exists,
            "issuer_matches": issuer_matches,
            "not_revoked": not revoked,
        },
    }