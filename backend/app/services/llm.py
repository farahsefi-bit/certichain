import json
import logging

import httpx
import numpy as np

from app.config import settings
from app.db import SessionLocal
from app.models import Diploma

log = logging.getLogger("certichain.llm")

SYSTEM = """Tu es un assistant d'analyse de diplômes universitaires.
À partir UNIQUEMENT des informations fournies, réponds en JSON strict :
{"summary": "résumé en français, 3 phrases maximum",
 "skills": [{"name": "compétence courte et normalisée", "evidence": ["intitulé de cours EXACT", ...]}]}
Règles :
- N'invente aucune compétence : chacune doit être justifiée par au moins un cours de la liste.
- Chaque élément de "evidence" doit être recopié EXACTEMENT depuis la liste des cours.
- Maximum 12 compétences. Réponds uniquement avec le JSON."""

# Repli déterministe quand Ollama est indisponible
KEYWORDS = {
    "Intelligence artificielle": ["machine learning", "deep learning", "intelligence artificielle", "ia"],
    "Cybersécurité": ["cybersécurité", "sécurité", "cryptographie"],
    "Développement mobile": ["android", "mobile", "ios", "flutter"],
    "Bases de données": ["base", "sql", "données"],
    "Développement web": ["web", "react", "javascript"],
    "Gestion de projet": ["gestion de projet", "agile", "scrum"],
}


def _fallback(payload: dict) -> dict:
    courses = payload["courses"]
    skills = []
    for skill, keys in KEYWORDS.items():
        ev = [c for c in courses if any(k in c.lower() for k in keys)]
        if ev:
            skills.append({"name": skill, "evidence": ev})
    return {"summary": _summary(payload, skills), "skills": skills}



def _chat_json(payload: dict) -> dict:
    r = httpx.post(f"{settings.ollama_url}/api/chat", timeout=180, json={
        "model": settings.llm_model, "stream": False, "format": "json",
        "options": {"temperature": 0.1},
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]})
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"])


def embed(texts: list[str]) -> list[list[float]]:
    r = httpx.post(f"{settings.ollama_url}/api/embed", timeout=120,
                   json={"model": settings.embed_model, "input": texts})
    r.raise_for_status()
    return r.json()["embeddings"]


def validate(raw: dict, courses: list[str]) -> dict:
    """Garde-fou anti-hallucination : on ne garde que les compétences dont les preuves existent."""
    allowed = set(courses)
    skills = []
    for s in raw.get("skills", [])[:12]:
        ev = [e for e in s.get("evidence", []) if e in allowed]
        if s.get("name") and ev:
            skills.append({"name": s["name"].strip(), "evidence": ev})
    return {"summary": raw.get("summary"), "skills": skills}


def _fallback(payload: dict) -> dict:
    courses = payload["courses"]
    skills = []
    for skill, keys in KEYWORDS.items():
        ev = [c for c in courses if any(k in c.lower() for k in keys)]
        if ev:
            skills.append({"name": skill, "evidence": ev})
    return {"summary": _summary(payload, skills), "skills": skills}


def _summary(payload: dict, skills: list[dict]) -> str:
    names = ", ".join(s["name"] for s in skills[:5]) or "compétences générales en informatique"
    return (f"Titulaire du diplôme « {payload['degree_title']} » ({payload['level']}, "
            f"domaine {payload['field']}) délivré par {payload['issuer']}. "
            f"Compétences acquises : {names}.")


def analyze(payload: dict) -> dict:
    courses = payload["courses"]
    if settings.llm_enabled:
        try:
            body = {k: payload[k] for k in ("degree_title", "field", "level", "courses")}
            result = validate(_chat_json(body), courses)
            if result["skills"]:
                if not result["summary"]:
                    result["summary"] = _summary(payload, result["skills"])
                return result
        except Exception as e:
            log.warning("LLM indisponible, repli par mots-clés : %s", e)
    return _fallback(payload)


def analyze_and_store(diploma_id: str) -> None:
    with SessionLocal() as db:
        d = db.get(Diploma, diploma_id)
        if not d:
            return
        result = analyze(json.loads(d.payload_json))
        names = [s["name"] for s in result["skills"]]
        try:
            vectors = embed(names) if names else []
        except Exception as e:
            log.warning("Embeddings indisponibles : %s", e)
            vectors = [[] for _ in names]
        for s, v in zip(result["skills"], vectors):
            s["embedding"] = v
        d.summary = result["summary"]
        d.skills_json = json.dumps(result["skills"], ensure_ascii=False)
        db.commit()


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    va, vb = np.array(a), np.array(b)
    return float(va @ vb / (np.linalg.norm(va) * np.linalg.norm(vb) + 1e-9))


def parse_query(query: str) -> list[str]:
    """Extrait les compétences recherchées. Repli : le texte entier."""
    if settings.llm_enabled:
        try:
            r = httpx.post(f"{settings.ollama_url}/api/chat", timeout=120, json={
                "model": settings.llm_model, "stream": False, "format": "json",
                "options": {"temperature": 0},
                "messages": [
                    {"role": "system", "content":
                     'Extrait les compétences recherchées. JSON strict : {"skills": ["..."]}. '
                     "Noms courts et normalisés, en français."},
                    {"role": "user", "content": query}]})
            r.raise_for_status()
            skills = json.loads(r.json()["message"]["content"]).get("skills", [])
            if skills:
                return [str(s) for s in skills][:6]
        except Exception as e:
            log.warning("parse_query en repli : %s", e)
    return [query]
def _summary(payload: dict, skills: list[dict]) -> str:
    names = ", ".join(s["name"] for s in skills[:5]) or "compétences générales en informatique"
    return (f"Titulaire du diplôme « {payload['degree_title']} » ({payload['level']}, "
            f"domaine {payload['field']}) délivré par {payload['issuer']}. "
            f"Compétences acquises : {names}.")