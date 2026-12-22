import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Diploma, User
from app.schemas import SearchIn
from app.security import require_role
from app.services import llm
from app.services.chain import ChainService, get_chain

router = APIRouter(prefix="/search", tags=["search"])

MIN_COVERAGE = 0.55   # à calibrer sur tes données de démo


@router.post("")
def search(body: SearchIn, db: Session = Depends(get_db),
           chain: ChainService = Depends(get_chain),
           _: User = Depends(require_role("company"))):
    required = llm.parse_query(body.query)
    try:
        req_vecs = llm.embed(required)
    except Exception:
        req_vecs = None

    results = []
    rows = db.query(Diploma).filter_by(searchable=True, status="ISSUED").all()
    for d in rows:
        if not d.skills_json:
            continue
        skills = json.loads(d.skills_json)
        if req_vecs:
            per_req = [max((llm.cosine(rv, s.get("embedding", [])) for s in skills), default=0.0)
                       for rv in req_vecs]
        else:   # repli lexical si les embeddings sont indisponibles
            per_req = [1.0 if any(r.lower() in s["name"].lower() for s in skills) else 0.0 for r in required]
        coverage = sum(per_req) / len(per_req)
        if min(per_req) < MIN_COVERAGE:       # il faut couvrir TOUTES les compétences demandées
            continue
        # on revérifie l'état sur la chaîne : un diplôme révoqué ne ressort jamais
        if chain.verify(d.hash)["revoked"]:
            continue
        p = json.loads(d.payload_json)
        results.append({
            "diploma_id": d.id, "candidate": p["student_name"].split()[0],   # prénom seulement
            "degree_title": p["degree_title"], "issuer": p["issuer"],
            "skills": [s["name"] for s in skills], "score": round(coverage, 3),
            "summary": d.summary,
        })
    results.sort(key=lambda r: r["score"], reverse=True)
    return {"required_skills": required, "results": results[:body.limit]}