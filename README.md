# NEXT ACTION AGENT | GENBA DAIICHI AI

NEXT ACTION AGENT turns a worker's vague concern into one small, reversible improvement. It does not merely answer a prompt: it asks targeted questions, compares three actions, selects the safest first step, writes an improvement card to Firestore, and uses later feedback to prepare the next action.

Built for the **Collaborative Partner** track of the 2026 All Things Agentic Hackathon.

## Problem

Small workplace problems often remain unresolved because the person experiencing them cannot yet organize the situation, does not have authority to redesign the whole process, or fears that suggesting a change will be taken as criticism of another person.

NEXT ACTION AGENT keeps the user at the center. It looks for a small experiment that is low-cost, observable, reversible, and compatible with workplace safety and human authority.

## Agent workflow

1. The user describes a workplace concern in their own words.
2. Gemini 3.5 Flash neutrally summarizes the concern and asks one or two focused clarification questions.
3. Gemini generates three concrete improvement options.
4. The agent compares time, cost, safety, authority, and reversibility.
5. The agent selects one first action and defines a visible success signal.
6. The backend writes the complete improvement card to Firestore automatically.
7. On a later visit, the user records whether the action worked, partly worked, or did not work.
8. Gemini extracts the learning and chooses the next small action; Firestore is updated.

The final decision always remains with the user.

## Architecture

![NEXT ACTION AGENT architecture](docs/architecture.svg)

- Frontend: HTML, CSS, vanilla JavaScript
- API: FastAPI on Cloud Run
- Agent framework: Google Gen AI SDK for Python
- Model: Gemini 3.5 Flash through Vertex AI
- State and memory: Firestore Native mode
- Build and delivery: Cloud Build and Artifact Registry

## Required technology evidence

- `google-genai` is declared in `requirements.txt`.
- `main.py` creates a Vertex AI client with `genai.Client(vertexai=True, ...)`.
- Gemini 3.5 Flash is selected through `GEMINI_MODEL`.
- The service has been built and deployed to Cloud Run in `asia-northeast1`.
- Improvement cards and feedback cycles are persisted in Firestore.

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Service and configured-model check |
| `POST` | `/api/analyze` | Clarification or improvement-card generation |
| `GET` | `/api/cards/{session_id}` | Load the anonymous browser session's cards |
| `POST` | `/api/cards/{card_id}/feedback` | Record results and generate the next action |

## Local setup

Prerequisites: Python 3.12+, a Google Cloud project, Application Default Credentials, Vertex AI API, and a Firestore Native database.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
gcloud auth application-default login
export GOOGLE_CLOUD_PROJECT=your-project-id
export GOOGLE_CLOUD_LOCATION=global
export GEMINI_MODEL=gemini-3.5-flash
uvicorn main:app --reload --port 8080
```

Open `http://localhost:8080`.

## Deploy from Google Cloud Shell

```bash
gcloud run deploy next-action-agent \
  --source . \
  --project YOUR_PROJECT_ID \
  --region asia-northeast1 \
  --allow-unauthenticated \
  --set-env-vars GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID,GOOGLE_CLOUD_LOCATION=global,GEMINI_MODEL=gemini-3.5-flash
```

Before deployment, enable Vertex AI, Cloud Run Admin, Cloud Build, Artifact Registry, and Firestore APIs. The Cloud Run runtime service account needs permission to call Vertex AI and read/write the selected Firestore database.

## Firestore schema

Collection: `improvement_cards`

Each document stores the original concern, clarification answers, category, priority, three options, the selected action, selection reason, success signal, check date, agent trace, feedback, learning, and next action. A browser-local anonymous session ID is used only to reload that browser's demo cards.

## Reliability and safety

- Pydantic validates input lengths and feedback values.
- Gemini is required to return structured JSON.
- Invalid or unavailable model responses return a controlled API error.
- Check dates are clamped to 1-14 days.
- User-visible content is escaped before rendering.
- The public demo warns against entering confidential company or personal information.
- AI proposals are suggestions; workplace rules, safety procedures, and authorized human judgment take priority.
- Production use should add authentication, organization-specific access control, rate limiting, retention rules, and formal monitoring.

## Hackathon demo proof

The demo video should show, in one continuous sequence:

1. the `.run.app` URL in the browser;
2. concern input and Gemini-generated clarification questions;
3. the selected first action and three compared options;
4. the Firestore saved badge and saved-card history;
5. feedback leading to the next action;
6. the Cloud Run service dashboard;
7. the Firestore `improvement_cards` document.

## License

MIT
