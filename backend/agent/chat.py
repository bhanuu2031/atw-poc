"""
AI Chat Agent powered by Groq.

Uses Groq's tool-calling API with llama-3.3-70b-versatile.
Maintains per-session conversation history.
Available tools:
  - get_dealer_score(dealer_id)
  - list_dealers(tier?)
  - compare_dealers(dealer_id_1, dealer_id_2)
  - get_at_risk_dealers()
  - get_dealer_summary()
"""

import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
_MODEL  = "llama-3.3-70b-versatile"

# In-memory session store: session_id -> list of messages
_sessions: dict[str, list[dict]] = {}

# ---------------------------------------------------------------------------
# Tool definitions for Groq tool use
# ---------------------------------------------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_dealer_score",
            "description": "Get the full health score breakdown for a specific dealer by their ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "dealer_id": {
                        "type": "string",
                        "description": "The dealer ID, e.g. DLR-001"
                    }
                },
                "required": ["dealer_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_dealers",
            "description": "List all dealers, optionally filtered by tier (Platinum, Gold, Silver, Bronze, At-Risk). Returns names, IDs, scores and tiers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tier": {
                        "type": "string",
                        "description": "Optional tier filter: Platinum, Gold, Silver, Bronze, or At-Risk",
                        "enum": ["Platinum", "Gold", "Silver", "Bronze", "At-Risk"]
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "compare_dealers",
            "description": "Compare two dealers side-by-side across all health score dimensions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "dealer_id_1": {"type": "string", "description": "First dealer ID"},
                    "dealer_id_2": {"type": "string", "description": "Second dealer ID"}
                },
                "required": ["dealer_id_1", "dealer_id_2"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_at_risk_dealers",
            "description": "Get all dealers in the At-Risk or Bronze tier with their key risk factors.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_dealer_summary",
            "description": "Get a portfolio-level summary: total dealers, tier distribution, average score, top and bottom performers.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
]

# ---------------------------------------------------------------------------
# Tool implementations — call the scoring engine / cache
# ---------------------------------------------------------------------------

def _execute_tool(name: str, args: dict) -> str:
    """Execute a tool call and return a JSON string result."""
    from d365.fetcher import get_dealers, get_dealer
    from scoring.engine import compute_score, score_all_dealers
    from db.cache import get_cached_score

    if name == "get_dealer_score":
        dealer_id = args["dealer_id"]
        cached = get_cached_score(dealer_id)
        if cached:
            return json.dumps(cached)
        dealer = get_dealer(dealer_id)
        if not dealer:
            return json.dumps({"error": f"Dealer {dealer_id} not found."})
        return json.dumps(compute_score(dealer))

    elif name == "list_dealers":
        dealers = get_dealers()
        scores  = score_all_dealers(dealers)
        tier_filter = args.get("tier")
        if tier_filter:
            scores = [s for s in scores if s["tier"] == tier_filter]
        result = [
            {
                "dealer_id":       s["dealer_id"],
                "dealer_name":     s["dealer_name"],
                "region":          s["region"],
                "account_manager": s["account_manager"],
                "composite_score": s["composite_score"],
                "tier":            s["tier"],
                "low_confidence":  s["low_confidence"],
            }
            for s in scores
        ]
        return json.dumps(result)

    elif name == "compare_dealers":
        id1, id2 = args["dealer_id_1"], args["dealer_id_2"]
        dealers = get_dealers()
        d1 = next((d for d in dealers if d["id"] == id1), None)
        d2 = next((d for d in dealers if d["id"] == id2), None)
        if not d1 or not d2:
            return json.dumps({"error": "One or both dealers not found."})
        s1 = compute_score(d1)
        s2 = compute_score(d2)
        comparison = {
            "dealer_1": {"id": id1, "name": s1["dealer_name"], "score": s1["composite_score"], "tier": s1["tier"], "dimensions": {k: v["score"] for k, v in s1["dimensions"].items()}},
            "dealer_2": {"id": id2, "name": s2["dealer_name"], "score": s2["composite_score"], "tier": s2["tier"], "dimensions": {k: v["score"] for k, v in s2["dimensions"].items()}},
        }
        return json.dumps(comparison)

    elif name == "get_at_risk_dealers":
        dealers = get_dealers()
        scores  = score_all_dealers(dealers)
        at_risk = [
            {
                "dealer_id":      s["dealer_id"],
                "dealer_name":    s["dealer_name"],
                "region":         s["region"],
                "composite_score":s["composite_score"],
                "tier":           s["tier"],
                "risk_flags":     s["risk_flags"],
            }
            for s in scores if s["tier"] in ("At-Risk", "Bronze")
        ]
        return json.dumps(at_risk)

    elif name == "get_dealer_summary":
        dealers = get_dealers()
        scores  = score_all_dealers(dealers)
        tier_counts: dict[str, int] = {}
        for s in scores:
            tier_counts[s["tier"]] = tier_counts.get(s["tier"], 0) + 1
        avg = round(sum(s["composite_score"] for s in scores) / len(scores), 1) if scores else 0
        summary = {
            "total_dealers": len(scores),
            "average_score": avg,
            "tier_distribution": tier_counts,
            "top_5": [{"name": s["dealer_name"], "score": s["composite_score"], "tier": s["tier"]} for s in scores[:5]],
            "bottom_5": [{"name": s["dealer_name"], "score": s["composite_score"], "tier": s["tier"]} for s in scores[-5:]],
        }
        return json.dumps(summary)

    return json.dumps({"error": f"Unknown tool: {name}"})


# ---------------------------------------------------------------------------
# Main chat function
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are the Dealer Intelligence Agent, an AI assistant specialised in dealer health analytics for an automotive distributor.

You have access to tools that let you query dealer scores, compare dealers, and identify at-risk accounts.

Guidelines:
- Be concise but insightful. Use bullet points for lists.
- Always cite specific scores and tiers when discussing dealers.
- When a dealer has risk flags, explain what they mean in plain language.
- Proactively suggest follow-up actions (e.g., "Consider a call to reactivate this dealer.").
- If a dealer has low_confidence = true, note that the score is based on limited order history.
- Tiers: Platinum ≥80, Gold 65–79, Silver 50–64, Bronze 35–49, At-Risk <35.
"""


def chat(session_id: str, user_message: str) -> str:
    """
    Process a chat turn. Maintains conversation history per session_id.
    Returns the agent's reply as a string.
    """
    # Initialise session
    if session_id not in _sessions:
        _sessions[session_id] = [{"role": "system", "content": SYSTEM_PROMPT}]

    messages = _sessions[session_id]
    messages.append({"role": "user", "content": user_message})

    # Agentic loop — keep calling Groq until no more tool calls
    while True:
        response = _client.chat.completions.create(
            model=_MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            max_tokens=2048,
            temperature=0.3,
        )

        msg = response.choices[0].message

        # No tool calls — we have the final answer
        if not msg.tool_calls:
            reply = msg.content or ""
            messages.append({"role": "assistant", "content": reply})
            return reply

        # Append assistant message with tool calls
        messages.append({
            "role":       "assistant",
            "content":    msg.content,
            "tool_calls": [
                {
                    "id":       tc.id,
                    "type":     "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in msg.tool_calls
            ],
        })

        # Execute each tool call and append results
        for tc in msg.tool_calls:
            tool_name = tc.function.name
            tool_args = json.loads(tc.function.arguments)
            tool_result = _execute_tool(tool_name, tool_args)
            messages.append({
                "role":         "tool",
                "tool_call_id": tc.id,
                "content":      tool_result,
            })


def clear_session(session_id: str) -> None:
    """Clear a session's conversation history."""
    _sessions.pop(session_id, None)


def get_session_length(session_id: str) -> int:
    """Return the number of messages in a session."""
    return len(_sessions.get(session_id, []))
