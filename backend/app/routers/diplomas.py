import json
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone

from cryptography.fernet import Fernet
from eth_account import Account
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.core.canonical import diploma_hash
from app.db import get_db
from app.models import Diploma, ShareToken, University, User
from app.schemas import ConsentIn, DiplomaCreate, DiplomaOut, ShareOut
from app.security import require_role
from app.services.chain import ChainService, get_chain
from app.services.llm import analyze_and_store

router = APIRouter(prefix="/diplomas", tags=["diplomas"])


def to_out(d: Diploma) -> DiplomaOut:
    p = json.loads(d.payload_json)
    skills = [s["name"] for s in json.loads(d.skills_json)] if d.skills_json else []
    return DiplomaOut(id=d.id, hash=d.hash, status=d.status, searchable=d.searchable,
                      summary=d.summary, skills=skills, degree_title=p["degree_title"],
                      issuer=p["issuer"], graduation_date=p["graduation_date"], created_at=d.created_at)


@router.post("", response_model=DiplomaOut, status_code=201)
def issue_diploma(
    body: DiplomaCreate,
    bg: BackgroundTasks,
    db: Session = Depends(get_db),
    chain: ChainService = Depends(get_chain),
    user: User = Depends(require_role("university")),
):
    uni = db.query(University).filter_by(user_id=user.id).one()
    student = db.query(User).filter_by(email=body.student_email.lower(), role="student").first()
    if not student:
        raise HTTPException(404, "Étudiant introuvable")

    diploma_id = str(uuid.uuid4())
    payload = {
        "version": 1, "diploma_id": diploma_id,
        "issuer": uni.name, "issuer_address": uni.eth_address,
        "student_id": student.id, "student_name": student.display_name,
        "degree_title": body.degree_title, "field": body.field, "level": body.level,
        "graduation_date": body.graduation_date.isoformat(), "honors": body.honors,
        "courses": body.courses, "salt": secrets.token_hex(16),
    }
    h = diploma_hash(payload)
    acct = Account.from_key(Fernet(settings.fernet_key.encode()).decrypt(uni.enc_private_key.encode()).decode())
    try:
        tx_hash = chain.issue(h, acct)
    except Exception as e:
        raise HTTPException(502, f"Échec de l'enregistrement sur la blockchain : {e}")

    d = Diploma(id=diploma_id, hash=h, issuer_id=uni.id, student_id=student.id,
                payload_json=json.dumps(payload, ensure_ascii=False), tx_hash=tx_hash)
    db.add(d)
    db.commit()
    bg.add_task(analyze_and_store, d.id)     # analyse LLM en tâche de fond
    return to_out(d)


@router.post("/{diploma_id}/revoke", response_model=DiplomaOut)
def revoke(
    diploma_id: str,
    db: Session = Depends(get_db),
    chain: ChainService = Depends(get_chain),
    user: User = Depends(require_role("university")),
):
    d = db.get(Diploma, diploma_id)
    uni = db.query(University).filter_by(user_id=user.id).one()
    if not d or d.issuer_id != uni.id:
        raise HTTPException(404, "Diplôme introuvable")
    acct = Account.from_key(Fernet(settings.fernet_key.encode()).decrypt(uni.enc_private_key.encode()).decode())
    chain.revoke(d.hash, acct)
    d.status = "REVOKED"
    db.commit()
    return to_out(d)


@router.get("/mine", response_model=list[DiplomaOut])
def mine(
    db: Session = Depends(get_db),
    user: User = Depends(require_role("student", "university", "company", "admin")),
):
    if user.role != "student":
        return []
    rows = db.query(Diploma).filter_by(student_id=user.id).all()
    return [to_out(d) for d in rows]


@router.patch("/{diploma_id}/consent", response_model=DiplomaOut)
def consent(diploma_id: str, body: ConsentIn, db: Session = Depends(get_db),
            user: User = Depends(require_role("student"))):
    d = db.get(Diploma, diploma_id)
    if not d or d.student_id != user.id:
        raise HTTPException(404, "Diplôme introuvable")
    d.searchable = body.searchable
    db.commit()
    return to_out(d)


@router.post("/{diploma_id}/share", response_model=ShareOut)
def share(diploma_id: str, db: Session = Depends(get_db), user: User = Depends(require_role("student"))):
    d = db.get(Diploma, diploma_id)
    if not d or d.student_id != user.id:
        raise HTTPException(404, "Diplôme introuvable")
    token = secrets.token_urlsafe(24)
    exp = datetime.now(timezone.utc) + timedelta(hours=settings.share_token_hours)
    db.add(ShareToken(token=token, diploma_id=d.id, expires_at=exp))
    db.commit()
    qr = json.dumps({"v": 1, "id": d.id, "h": d.hash, "t": token}, separators=(",", ":"))
    return ShareOut(qr_payload=qr, expires_at=exp)