# CertiChain : vérification intelligente des diplômes

Projet de Développement Mobile (II3-GL, 2026/2027), encadré par Mme Amina Jarraya.

Auteure : Farah Sefi

CertiChain permet de lutter contre la falsification des diplômes et de simplifier leur vérification.
Application Android (Kotlin, Jetpack Compose) + backend FastAPI + smart contract Solidity + LLM local (Llama via Ollama).

## Fonctionnalités testées toutes avec succèes en  video
- Une université délivre un diplôme numérique.
- Le hash du diplôme est enregistré sur la blockchain (Ethereum local, Hardhat).
- L'étudiante partage son diplôme via un QR code temporaire (24 h) et consent à apparaître dans la recherche.
- L'entreprise scanne le QR : verdict VALID / REVOKED / INVALID avec 4 contrôles (contenu intact, présent sur la blockchain, émetteur autorisé, non révoqué).
- Le LLM génère un résumé et les compétences acquises (chaque compétence cite un cours du diplôme).
- Recherche de candidats en langage naturel, par exemple : « Trouver les candidats ayant des compétences en intelligence artificielle et en cybersécurité ».

## Architecture
```
App Android (Kotlin/Compose)  ->  Backend FastAPI (JWT, rôles)  ->  Blockchain Ethereum locale (Hardhat)
                                                              ->  Ollama (Llama 3.2 3B + embeddings)
```
- `contracts/` : smart contract `DiplomaRegistry.sol` + 9 tests Hardhat
- `backend/` : API FastAPI, SQLite, hash canonique, vérification, LLM
- `android/` : application mobile (Hilt, Retrofit, CameraX, ZXing)

## Prérequis
Node.js 20+, Python 3.11+, Ollama, Android Studio, un téléphone Android sur le même Wi-Fi que le PC.

## Lancer la démo
1. `cd contracts` puis `npx hardhat node` (laisser ouvert)
2. Autre terminal : `npx hardhat run scripts/deploy.js --network localhost`, puis copier l'adresse dans `backend/.env` (voir `backend/.env.example`)
3. `ollama serve` (modèles : `llama3.2:3b` et `nomic-embed-text`)
4. `cd backend`, activer le venv, `uvicorn app.main:app --host 0.0.0.0 --port 8000`
5. Autre terminal : `python -m scripts.seed`
6. Dans `android/app/build.gradle.kts`, mettre l'IP du PC dans `API_BASE_URL`, puis lancer l'app sur le téléphone

## Comptes de démonstration
| Rôle | Email | Mot de passe |
|---|---|---|
| Étudiante | farah@student.dev | student1234 |
| Université | ensi@univ.dev | univ12345 |
| Entreprise | hr@acme.dev | company1234 |
| Admin (API uniquement) | admin@certichain.dev | admin1234 |

L'administration (autorisation des universités) se fait via l'API (`POST /admin/universities`).

## Choix techniques
- Kotlin natif avec Jetpack Compose, cohérent avec le cours d'Android natif.
- Blockchain Ethereum locale (Hardhat, Solidity) : gratuite et reproductible, même modèle d'exécution qu'Ethereum/Polygon.
- Llama 3.2 en local via Ollama : aucune API payante.
- Seul le hash du diplôme est écrit sur la blockchain, aucune donnée personnelle.
- Anti-hallucination : une compétence n'est retenue que si elle cite un cours existant du diplôme.

## 3 Vidéos de démonstration

https://drive.google.com/file/d/1KO44wdDfX0-gqsauNJDRXt30gKGCJxrk/view?usp=sharing

https://drive.google.com/file/d/1kfqd47iTAR1nLZI6eRHQ-E23tBLg5_j5/view?usp=sharing

https://drive.google.com/file/d/1rnjdsV8xxRGtl7aIv0sA3lZ_GB2W5V7a/view?usp=sharing
