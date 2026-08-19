# NEXT ACTION AGENT | GENBA DAIICHI AI

NEXT ACTION AGENT turns a worker's vague concern into one small, reversible improvement.

It does not merely answer a prompt. It asks targeted questions, compares three possible actions, selects a practical first step, writes an improvement card to Firestore, and uses later feedback to prepare the next action.

Built for the **Collaborative Partner** track of the **2026 All Things Agentic Hackathon**.

## Problem

Small workplace problems often remain unresolved because the person experiencing them may not yet be able to organize the situation, may not have authority to redesign the whole process, or may worry that suggesting a change will be taken as criticism of another person.

NEXT ACTION AGENT keeps the user at the center.

It looks for a small experiment that is:

* low-cost;
* observable;
* reversible;
* compatible with workplace safety;
* within appropriate human authority.

The goal is not to replace human judgment, but to help someone move from a vague concern to one realistic first action.

## Agent workflow

1. The user describes a workplace concern in their own words.
2. Gemini 3.5 Flash neutrally summarizes the concern.
3. The agent asks one or two focused clarification questions when important context is missing.
4. Gemini generates three concrete improvement options.
5. The agent compares the options based on:

   * time;
   * cost;
   * safety;
   * authority;
   * reversibility.
6. The agent selects one practical **FIRST ACTION**.
7. A visible success signal and check date are defined.
8. The backend writes the complete improvement card to Firestore automatically.
9. On a later visit, the user records whether the action:

   * worked;
   * partly worked;
   * did not work.
10. Gemini extracts the learning from that feedback and proposes the next small action.
11. Firestore is updated with the new learning and next action.

The final decision always remains with the user.

## Architecture

![NEXT ACTION AGENT architecture](docs/architecture.svg)

### Technology stack

* **Frontend:** HTML, CSS, vanilla JavaScript
* **API:** FastAPI on Google Cloud Run
* **Agent architecture:** Custom agent workflow built with the Google Gen AI SDK for Python
* **Model:** Gemini 3.5 Flash through Vertex AI
* **State and memory:** Firestore Native mode
* **Build and delivery:** Cloud Build and Artifact Registry

## Required technology evidence

* `google-genai` is declared in `requirements.txt`.
* `main.py` creates a Vertex AI client with `genai.Client(vertexai=True, ...)`.
* Gemini 3.5 Flash is selected through the `GEMINI_MODEL` environment variable.
* The service is deployed to Google Cloud Run in `asia-northeast1`.
* Improvement cards and feedback cycles are persisted in Firestore.

## API

| Method | Endpoint                        | Purpose                                      |
| ------ | ------------------------------- | -------------------------------------------- |
| `GET`  | `/health`                       | Service and configured-model check           |
| `POST` | `/api/analyze`                  | Clarification or improvement-card generation |
| `GET`  | `/api/cards/{session_id}`       | Load the anonymous browser session's cards   |
| `POST` | `/api/cards/{card_id}/feedback` | Record results and generate the next action  |

## Local setup

### Prerequisites

You need:

* Python 3.12+
* a Google Cloud project
* Application Default Credentials
* Vertex AI API enabled
* Firestore Native database enabled

### Install and run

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

Open:

```text
http://localhost:8080
```

## Reproducible testing instructions

After starting the service, open:

```text
http://localhost:8080
```

Then reproduce the main agent workflow.

### Test 1 — Submit a workplace concern

Enter a simple workplace concern, for example:

```text
Important information is sometimes missed during shift handoffs.
```

Submit the concern.

Confirm that the agent:

* neutrally summarizes the concern;
* identifies missing context;
* asks one or two focused clarification questions.

### Test 2 — Answer the clarification questions

Answer the questions using simple workplace context.

Confirm that the agent generates **three improvement options**.

Confirm that the options are compared using factors such as:

* time;
* cost;
* safety;
* authority;
* reversibility.

### Test 3 — Confirm FIRST ACTION

Confirm that the agent selects one practical **FIRST ACTION**.

The result should also include:

* a reason for the selection;
* a visible success signal;
* a check date.

### Test 4 — Confirm Firestore persistence

Confirm that the completed improvement card is saved.

The saved card should remain associated with the anonymous browser session and be available for later review.

### Test 5 — Submit feedback

Submit one of the available feedback outcomes:

* worked;
* partly worked;
* did not work.

Confirm that Gemini:

* extracts learning from the result;
* generates the next small action;
* updates the stored improvement record.

### Basic service check

Open:

```text
GET /health
```

A successful response confirms that the service is running and shows the configured Gemini model.

## Deploy from Google Cloud Shell

```bash
gcloud run deploy next-action-agent \
  --source . \
  --project YOUR_PROJECT_ID \
  --region asia-northeast1 \
  --allow-unauthenticated \
  --set-env-vars GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID,GOOGLE_CLOUD_LOCATION=global,GEMINI_MODEL=gemini-3.5-flash
```

Before deployment, enable the required Google Cloud services, including:

* Vertex AI
* Cloud Run Admin
* Cloud Build
* Artifact Registry
* Firestore

The Cloud Run runtime service account needs permission to:

* call Vertex AI;
* read and write the selected Firestore database.

## Firestore schema

Collection:

```text
improvement_cards
```

Each document stores information such as:

* original workplace concern;
* clarification answers;
* category;
* priority;
* three improvement options;
* selected FIRST ACTION;
* selection reason;
* success signal;
* check date;
* agent trace;
* feedback;
* learning;
* next action.

A browser-local anonymous session ID is used only to reload that browser's demo cards.

## Reliability and safety

NEXT ACTION AGENT is designed as a decision-support tool, not an autonomous authority.

Current safeguards include:

* Pydantic validation of input lengths and feedback values;
* structured JSON responses from Gemini;
* controlled API errors for invalid or unavailable model responses;
* check dates limited to 1–14 days;
* escaping of user-visible content before rendering;
* a warning against entering confidential company or personal information;
* human authority retained for every final decision.

AI-generated proposals are suggestions.

Workplace rules, safety procedures, organizational authority, and authorized human judgment always take priority.

For production use, additional controls should include:

* authentication;
* organization-specific access control;
* rate limiting;
* retention policies;
* formal monitoring.

## Hackathon demo proof

The demo video shows the end-to-end NEXT ACTION AGENT workflow running on Google Cloud.

It includes:

* the live `.run.app` URL in the browser;
* workplace concern input;
* Gemini-generated clarification;
* comparison of three improvement options;
* selection of a practical **FIRST ACTION**;
* Firestore saved status and saved improvement card;
* the complete agent workflow operating through the deployed application.

The demo also identifies the Gemini model, Google Cloud environment, and custom agent workflow built with the Google Gen AI SDK.

## License

MIT
