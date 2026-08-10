import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from google import genai
from google.cloud import firestore
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).parent
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "next-action-agent")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "global")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
JST = timezone(timedelta(hours=9))

app = FastAPI(title="NEXT ACTION AGENT", version="2.0.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

db = firestore.Client(project=PROJECT_ID)
ai = genai.Client(vertexai=True, project=PROJECT_ID, location=LOCATION)


class AnalyzeRequest(BaseModel):
    session_id: str = Field(min_length=6, max_length=120)
    problem: str = Field(min_length=5, max_length=2000)
    answers: list[dict[str, str]] = Field(default_factory=list, max_length=2)


class FeedbackRequest(BaseModel):
    session_id: str = Field(min_length=6, max_length=120)
    result: Literal["worked", "partly", "not_worked"]
    note: str = Field(default="", max_length=2000)


def extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.S)
        if not match:
            raise HTTPException(502, "AIの応答を読み取れませんでした。もう一度お試しください。")
        return json.loads(match.group(0))


def generate_json(prompt: str) -> dict[str, Any]:
    try:
        response = ai.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config={
                "temperature": 0.35,
                "response_mime_type": "application/json",
            },
        )
        return extract_json(response.text or "")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"Geminiとの通信に失敗しました: {type(exc).__name__}") from exc


CLARIFY_PROMPT = """
あなたは、働く人の小さな違和感を、無理なく試せる改善へ変える協働型AIエージェントです。
人や組織を責めず、現場の安全を優先し、最終判断は必ず利用者に残してください。

入力された困りごとを中立的に整理し、小さく安全な改善案を選ぶために役立つ確認を1〜2問だけ作ってください。
質問は、現場の安全、困る頻度、影響範囲、利用者が変更できる範囲のうち、本当に判断に必要なものを優先します。
すでに詳しく書かれていても、Collaborative Partnerとして利用者の意図を確認する質問を最低1問返してください。
必ず次のJSONだけを返してください。
{
  "status":"needs_clarification",
  "summary":"困りごとの中立的な整理",
  "category":"仮の課題分類",
  "questions":["質問1","質問2"]
}

困りごと:
{problem}
"""


DECIDE_PROMPT = """
あなたは、働く人の小さな違和感を、無理なく試せる改善へ変える協働型AIエージェントです。
人や組織を責めず、現場の安全を優先し、最終判断は必ず利用者に残してください。

困りごとと追加質問への回答を整理し、改善案を3案作ってください。
費用、時間、安全、権限、元に戻しやすさを比較し、AIが最初に試す1案を選んでください。
最初の一歩は、今日または次の勤務で実行でき、結果を観察できる小さな行動にしてください。
必ず次のJSONだけを返してください。

{
  "status":"ready",
  "summary":"困りごとの中立的な整理",
  "category":"標準化不足など短い分類",
  "priority":"高|中|低",
  "priority_reason":"優先度の短い理由",
  "ideas":[
    {"title":"案名","action":"具体的な行動","reason":"利点と注意点"},
    {"title":"案名","action":"具体的な行動","reason":"利点と注意点"},
    {"title":"案名","action":"具体的な行動","reason":"利点と注意点"}
  ],
  "selected_index":0,
  "selection_reason":"最初の一歩に選んだ理由",
  "first_action":"今日または次の勤務で行える、観察可能な小さな行動",
  "success_signal":"うまくいったか確認できる簡単な目印",
  "check_after_days":3,
  "safety_note":"安全・権限・個人情報に関する注意。なければ空文字"
}

困りごと:
{problem}

これまでの追加質問と回答:
{answers}
"""


FOLLOWUP_PROMPT = """
あなたは現場改善の協働型AIです。下の改善カードと実施結果を見て、責めずに結果を整理し、次の小さな一歩を1つ提案してください。
失敗を断定せず、元に戻せる・短時間・低コストな案を優先してください。
必ずJSONだけを返してください。
{
  "result_summary":"結果の中立的な整理",
  "learning":"今回分かったこと",
  "next_action":"次に試す具体的な小さな一歩",
  "why_next":"その一歩を選んだ理由",
  "check_after_days":3
}

改善カード:
{card}

結果: {result}
メモ: {note}
"""


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME}


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    if not req.answers:
        prompt = CLARIFY_PROMPT.replace("{problem}", req.problem)
        result = generate_json(prompt)
        questions = [str(q).strip() for q in result.get("questions", []) if str(q).strip()][:2]
        if not questions:
            raise HTTPException(502, "追加質問を作成できませんでした。もう一度お試しください。")
        return {
            "status": "needs_clarification",
            "summary": result.get("summary", req.problem),
            "category": result.get("category", "確認中"),
            "questions": questions,
        }

    answers_text = "\n".join(
        f"Q: {item.get('question', '')}\nA: {item.get('answer', '')}" for item in req.answers
    )
    prompt = DECIDE_PROMPT.replace("{problem}", req.problem).replace("{answers}", answers_text)
    result = generate_json(prompt)

    if result.get("status") != "ready":
        raise HTTPException(502, "改善案を作成できませんでした。回答を短くしてもう一度お試しください。")

    now = datetime.now(JST)
    days = max(1, min(int(result.get("check_after_days", 3)), 14))
    ideas = result.get("ideas", [])
    selected_index = max(0, min(int(result.get("selected_index", 0)), max(len(ideas) - 1, 0)))
    selected = ideas[selected_index] if ideas else {"title": "最初の一歩", "action": result.get("first_action", "")}

    card_id = str(uuid4())
    card = {
        "card_id": card_id,
        "session_id": req.session_id,
        "problem": req.problem,
        "answers": req.answers,
        "summary": result.get("summary", req.problem),
        "category": result.get("category", "その他"),
        "priority": result.get("priority", "中"),
        "priority_reason": result.get("priority_reason", ""),
        "ideas": ideas,
        "selected_index": selected_index,
        "selected_idea": selected,
        "selection_reason": result.get("selection_reason", ""),
        "first_action": result.get("first_action") or selected.get("action", ""),
        "success_signal": result.get("success_signal", ""),
        "safety_note": result.get("safety_note", ""),
        "status": "pending",
        "created_at": now,
        "check_date": now + timedelta(days=days),
        "updated_at": now,
        "model": MODEL_NAME,
        "agent_steps": [
            "困りごとを中立的に整理",
            "利用者へ1〜2問だけ追加確認",
            "改善案を3案生成",
            "費用・時間・安全・権限・戻しやすさを比較",
            "最初に試す一歩を選択",
            "Firestoreへ改善カードを保存",
        ],
    }
    db.collection("improvement_cards").document(card_id).set(card)
    return {"status": "saved", "card": serialize_card(card)}


def serialize_card(card: dict[str, Any]) -> dict[str, Any]:
    output = dict(card)
    for key in ("created_at", "check_date", "updated_at", "reviewed_at"):
        value = output.get(key)
        if hasattr(value, "isoformat"):
            output[key] = value.isoformat()
    return output


@app.get("/api/cards/{session_id}")
def list_cards(session_id: str):
    docs = (
        db.collection("improvement_cards")
        .where("session_id", "==", session_id)
        .stream()
    )
    cards = [serialize_card(doc.to_dict()) for doc in docs]
    cards.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return {"cards": cards}


@app.post("/api/cards/{card_id}/feedback")
def feedback(card_id: str, req: FeedbackRequest):
    ref = db.collection("improvement_cards").document(card_id)
    snap = ref.get()
    if not snap.exists:
        raise HTTPException(404, "改善カードが見つかりません。")
    card = snap.to_dict()
    if card.get("session_id") != req.session_id:
        raise HTTPException(403, "この改善カードを更新できません。")

    prompt = (
        FOLLOWUP_PROMPT
        .replace("{card}", json.dumps(serialize_card(card), ensure_ascii=False))
        .replace("{result}", req.result)
        .replace("{note}", req.note or "メモなし")
    )
    next_step = generate_json(prompt)
    now = datetime.now(JST)
    days = max(1, min(int(next_step.get("check_after_days", 3)), 14))
    update = {
        "status": "reviewed",
        "feedback_result": req.result,
        "feedback_note": req.note,
        "result_summary": next_step.get("result_summary", ""),
        "learning": next_step.get("learning", ""),
        "next_action": next_step.get("next_action", ""),
        "why_next": next_step.get("why_next", ""),
        "next_check_date": now + timedelta(days=days),
        "reviewed_at": now,
        "updated_at": now,
        "followup_agent_steps": [
            "利用者の結果を記録",
            "結果から学びを整理",
            "次の小さな一歩を選択",
            "Firestoreの改善カードを更新",
        ],
    }
    ref.update(update)
    card.update(update)
    return {"status": "updated", "card": serialize_card(card)}
