from cryptography.fernet import Fernet
from eth_account import Account
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import University, User
from app.schemas import UniversityCreate
from app.security import hash_password, require_role
from app.services.chain import ChainService, get_chain

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/universities", status_code=201)
def create_university(
    body: UniversityCreate,
    db: Session = Depends(get_db),
    chain: ChainService = Depends(get_chain),
    _: User = Depends(require_role("admin")),
):
    if db.query(User).filter_by(email=body.email.lower()).first():
        raise HTTPException(409, "Email déjà utilisé")
    acct = Account.create()
    chain.fund(acct.address)          # gaz sur le réseau local
    chain.add_issuer(acct.address)    # autorisation dans le contrat
    user = User(email=body.email.lower(), password_hash=hash_password(body.password),
                role="university", display_name=body.name)
    db.add(user)
    db.flush()
    enc = Fernet(settings.fernet_key.encode()).encrypt(acct.key.hex().encode()).decode()
    db.add(University(user_id=user.id, name=body.name, eth_address=acct.address, enc_private_key=enc))
    db.commit()
    return {"name": body.name, "eth_address": acct.address}