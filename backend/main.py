"""
Dealer Intelligence Agent — FastAPI Backend
Phase 0 POC
"""

import os
import sys
from pathlib import Path

# Ensure backend package root is in path
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from db.cache import init_db, get_cached_score, set_cached_score, get_all_cached_scores, invalidate_cache, cache_stats
from scoring.engine import compute_score, score_all_dealers
from d365.fetcher import get_dealers, get_dealer, is_using_dummy_data
from agent.chat import chat, clear_session, get_session_length

load_dotenv()

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Dealer Intelligence Agent API",
    description="Phase 0 POC — Dealer Health Scoring & AI Chat",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Startup: initialise DB and pre-compute scores
# ---------------------------------------------------------------------------
@app.on_event("startup")
async def startup():
    init_db()
    # Pre-warm cache on startup
    dealers = get_dealers()
    scored  = score_all_dealers(dealers)
    for s in scored:
        set_cached_score(s["dealer_id"], s)
    print(f"[startup] Scored and cached {len(scored)} dealers.")


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    message_count: int


class ClearSessionRequest(BaseModel):
    session_id: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
def health_check():
    """Health check + system status."""
    return {
        "status":         "ok",
        "data_source":    "dummy" if is_using_dummy_data() else "d365",
        "cache":          cache_stats(),
    }


@app.get("/api/dealers")
def get_all_dealers_scored():
    """
    Return all dealers with computed health scores.
    Uses SQLite cache; recomputes if cache miss.
    """
    cached = get_all_cached_scores()

    if len(cached) == 25:  # All dealers cached
        return {"dealers": cached, "source": "cache"}

    dealers = get_dealers()
    scored  = score_all_dealers(dealers)
    for s in scored:
        set_cached_score(s["dealer_id"], s)

    return {"dealers": scored, "source": "computed"}


@app.get("/api/dealers/{dealer_id}")
def get_dealer_detail(dealer_id: str):
    """
    Return full score breakdown for a single dealer.
    """
    cached = get_cached_score(dealer_id)
    if cached:
        return {"dealer": cached, "source": "cache"}

    dealer = get_dealer(dealer_id)
    if not dealer:
        raise HTTPException(status_code=404, detail=f"Dealer {dealer_id} not found.")

    scored = compute_score(dealer)
    set_cached_score(dealer_id, scored)
    return {"dealer": scored, "source": "computed"}


@app.post("/api/scores/refresh")
def refresh_scores():
    """Force recompute all scores and refresh the cache."""
    invalidate_cache()
    dealers = get_dealers()
    scored  = score_all_dealers(dealers)
    for s in scored:
        set_cached_score(s["dealer_id"], s)
    return {
        "message":       f"Refreshed scores for {len(scored)} dealers.",
        "dealers_scored": len(scored),
    }


@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest):
    """
    AI chat endpoint. Accepts a session_id + message,
    returns the agent's reply.
    """
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    try:
        reply = chat(req.session_id, req.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    return ChatResponse(
        session_id=req.session_id,
        reply=reply,
        message_count=get_session_length(req.session_id),
    )


@app.post("/api/chat/clear")
def clear_chat_session(req: ClearSessionRequest):
    """Clear a chat session's conversation history."""
    clear_session(req.session_id)
    return {"message": f"Session {req.session_id} cleared."}


@app.get("/api/tiers/summary")
def tier_summary():
    """Quick tier distribution summary for the dashboard header."""
    cached = get_all_cached_scores()
    if not cached:
        dealers = get_dealers()
        cached  = score_all_dealers(dealers)

    tier_counts: dict[str, int] = {}
    total_score = 0.0
    at_risk = []

    for s in cached:
        t = s["tier"]
        tier_counts[t] = tier_counts.get(t, 0) + 1
        total_score += s["composite_score"]
        if t in ("At-Risk", "Bronze"):
            at_risk.append({"dealer_id": s["dealer_id"], "dealer_name": s["dealer_name"], "score": s["composite_score"], "tier": t})

    avg = round(total_score / len(cached), 1) if cached else 0
    return {
        "total_dealers":     len(cached),
        "average_score":     avg,
        "tier_distribution": tier_counts,
        "at_risk_dealers":   at_risk,
    }
