from fastapi import FastAPI

from app.db import Base, engine
from app.routers import auth, admin, diplomas, verify, search

app = FastAPI(title="CertiChain API", version="0.1.0")
Base.metadata.create_all(bind=engine)
app.include_router(auth.router)


@app.get("/health")
def health():
    return {"status": "ok"}
from app.routers import admin, auth, diplomas, verify  # , search (à l'étape 4)

app.include_router(admin.router)
app.include_router(diplomas.router)
app.include_router(verify.router)
app.include_router(search.router) 
app.include_router(search.router)  # à décommenter à l'étape 4