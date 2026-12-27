import json

from app.core.canonical import diploma_hash
from app.services.verification import evaluate

PAYLOAD = {"degree_title": "Master IA", "student_name": "farah", "salt": "abc"}
JSON = json.dumps(PAYLOAD)
H = diploma_hash(PAYLOAD)
ADDR = "0xAbC0000000000000000000000000000000000001"


def chain(exists=True, issuer=ADDR, revoked=False):
    return {"exists": exists, "issuer": issuer, "issued_at": 1, "revoked": revoked, "revoked_at": 0}


def test_valide():
    assert evaluate(H, JSON, ADDR, chain())["verdict"] == "VALID"


def test_revoque():
    assert evaluate(H, JSON, ADDR, chain(revoked=True))["verdict"] == "REVOKED"


def test_absent_de_la_chaine():
    assert evaluate(H, JSON, ADDR, chain(exists=False))["verdict"] == "INVALID"


def test_base_falsifiee():
    tampered = json.dumps({**PAYLOAD, "degree_title": "Doctorat"})
    r = evaluate(H, tampered, ADDR, chain())
    assert r["verdict"] == "INVALID" and r["checks"]["hash_matches_payload"] is False


def test_mauvais_emetteur():
    other = "0xAbC0000000000000000000000000000000000002"
    assert evaluate(H, JSON, ADDR, chain(issuer=other))["verdict"] == "INVALID"