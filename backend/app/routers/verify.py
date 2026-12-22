import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Diploma, ShareToken
from app.schemas import VerifySharedIn
from app.services.chain import ChainService, get_chain
from app.services.verification import evaluate

router = APIRouter(prefix="/verify", tags=["verify"])


@router.get("/{hash_hex}")
def verify_public(hash_hex: str, chain: ChainService = Depends(get_chain)):
    """État public minimal : aucune donnée personnelle."""
    if len(hash_hex) != 64:
        raise HTTPException(422, "Hash invalide")
    r = chain.verify(hash_hex)
    return {"exists": r["exists"], "revoked": r["revoked"], "issuer_address": r["issuer"] if r["exists"] else None}


@router.post("/shared")
def verify_shared(body: VerifySharedIn, db: Session = Depends(get_db),
                  chain: ChainService = Depends(get_chain)):
    tok = db.get(ShareToken, body.token)
    now = datetime.now(timezone.utc)
    if (not tok or tok.diploma_id != body.diploma_id or tok.revoked
            or tok.expires_at.replace(tzinfo=timezone.utc) < now):
        raise HTTPException(403, "Jeton de partage invalide ou expiré")
    d = db.get(Diploma, body.diploma_id)
    result = evaluate(d.hash, d.payload_json, d.issuer.eth_address, chain.verify(d.hash))
    p = json.loads(d.payload_json)
    return {
        **result,
        "diploma": {
            "student_name": p["student_name"], "degree_title": p["degree_title"],
            "field": p["field"], "level": p["level"], "issuer": p["issuer"],
            "graduation_date": p["graduation_date"], "honors": p["honors"],
            "courses": p["courses"],
        },
        "summary": d.summary,
        "skills": [s["name"] for s in json.loads(d.skills_json)] if d.skills_json else [],
        "tx_hash": d.tx_hash,
    }