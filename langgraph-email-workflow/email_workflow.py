"""Lesson 3.2: Agent Workflows with LangGraph.

Reads the newest email from a test Gmail inbox, classifies it with Gemini,
routes it using plain Python rules, and either drafts a reply, flags it for
human review, or takes no action — then logs the outcome.

Safety: This script ONLY reads, drafts, and flags. It never sends email.
"""

import argparse
import email
import imaplib
import os
from email.header import decode_header
from typing import TypedDict

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph

load_dotenv()

CHAT_MODEL = "gemini-2.5-flash"
_llm = None


def get_llm():
    """Lazily create the Gemini client so offline tests can import this file without an API key."""
    global _llm
    if _llm is None:
        _llm = ChatGoogleGenerativeAI(model=CHAT_MODEL, temperature=0)
    return _llm


# ---- STEP 1: READ THE NEWEST EMAIL ----


def decode_text(value):
    if not value:
        return ""
    decoded = decode_header(value)
    result = ""
    for part, encoding in decoded:
        if isinstance(part, bytes):
            result += part.decode(encoding or "utf-8", errors="ignore")
        else:
            result += part
    return result


def get_email_body(msg):
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    return payload.decode("utf-8", errors="ignore")
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            return payload.decode("utf-8", errors="ignore")
    return ""


def get_latest_email():
    gmail_address = os.getenv("GMAIL_ADDRESS")
    gmail_app_password = os.getenv("GMAIL_APP_PASSWORD")
    if not gmail_address or not gmail_app_password:
        raise RuntimeError(
            "GMAIL_ADDRESS and GMAIL_APP_PASSWORD must be set in .env "
            "(or run with --demo to test offline)."
        )

    print("📬 Reading Gmail...")
    mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    mail.login(gmail_address, gmail_app_password)
    mail.select("INBOX")
    status, messages = mail.search(None, "ALL")
    email_ids = messages[0].split()
    if not email_ids:
        mail.logout()
        raise RuntimeError("Inbox is empty.")

    latest_email_id = email_ids[-1]
    status, data = mail.fetch(latest_email_id, "(RFC822)")
    msg = email.message_from_bytes(data[0][1])
    result = {
        "sender": decode_text(msg.get("From")),
        "subject": decode_text(msg.get("Subject")),
        "body": get_email_body(msg),
    }
    mail.logout()
    return result


# ---- STEP 3 (+ PRACTICE TASK 3): PARSE FREE TEXT INTO DATA ----


def parse_reply(text: str) -> dict:
    """Parse Gemini's labelled lines into a dict.

    Hardened against markdown bold (**Intent:**) and trailing punctuation (Yes.).
    """
    lines = text.splitlines()
    intent = ""
    urgency = ""
    needs_reply = False
    summary = ""

    for line in lines:
        cleaned = line.replace("*", "").strip()
        lower = cleaned.lower()
        if lower.startswith("intent:"):
            intent = cleaned.split(":", 1)[1].strip()
        elif lower.startswith("urgency:"):
            urgency = cleaned.split(":", 1)[1].strip().rstrip(".!,")
        elif lower.startswith("needs reply:"):
            value = cleaned.split(":", 1)[1].strip().lower().rstrip(".!,")
            needs_reply = value == "yes"
        elif lower.startswith("summary:"):
            summary = cleaned.split(":", 1)[1].strip()

    return {
        "intent": intent,
        "urgency": urgency,
        "needs_reply": needs_reply,
        "summary": summary,
    }


# ---- STEP 4: SHARED STATE ----


class EmailState(TypedDict):
    sender: str
    subject: str
    body: str
    intent: str
    urgency: str
    needs_reply: bool
    summary: str
    email_context: str
    draft_reply: str
    action: str


# ---- STEP 5: NODE 1 — CLASSIFY ----


def classify_email(state: EmailState):
    print("\n🧠 NODE: classify_email")
    prompt = f"""
You are an intelligent email assistant. Analyze this email.

From: {state["sender"]}
Subject: {state["subject"]}
Body: {state["body"]}

Determine:
1. Intent
2. Urgency: Low, Medium, or High
3. Whether a reply is required
4. A short summary

Return exactly in this format:
Intent: ...
Urgency: ...
Needs Reply: Yes or No
Summary: ...
"""
    response = get_llm().invoke(prompt)
    text = response.content if isinstance(response.content, str) else str(response.content)
    print("\nGemini says:")
    print(text)
    return parse_reply(text)


# ---- STEP 6 (+ PRACTICE TASK 2): NODE 2 — DECIDE ----


def decide_action(state: EmailState):
    print("\n🔀 NODE: decide_action")
    # Newsletter rule comes first so urgent newsletters still get no_action
    if "newsletter" in state["intent"].lower():
        action = "no_action"
    elif state["urgency"].lower() == "high":
        action = "flag_for_review"
    elif state["needs_reply"]:
        action = "draft_reply"
    else:
        action = "no_action"

    print(f"Decision: {action}")
    return {"action": action}


# ---- STEP 7: NODES 3 & 4 — DRAFT OR FLAG ----


def draft_reply(state: EmailState):
    print("\n✍️ NODE: draft_reply")
    prompt = f"""
You are helping me reply to an email.

Original email:
From: {state["sender"]}
Subject: {state["subject"]}
Body: {state["body"]}

Write a concise, professional reply.
Rules:
- Do not invent facts.
- Do not make commitments that are not present.
- Be polite.
- Keep it short.
- Return only the email body.
"""
    response = get_llm().invoke(prompt)
    draft = response.content if isinstance(response.content, str) else str(response.content)
    print("\nDraft generated:")
    print("-" * 50)
    print(draft)
    print("-" * 50)
    return {"draft_reply": draft}


def flag_for_review(state: EmailState):
    print("\n🚨 NODE: flag_for_review")
    print("\n⚠️ IMPORTANT EMAIL")
    print("Subject:", state["subject"])
    print("Urgency:", state["urgency"])
    print("Summary:", state["summary"])
    return {}


# ---- PRACTICE TASK 4: NODE 5 — LOG RESULT ----


def log_result(state: EmailState):
    print(f"\n📝 NODE: log_result -> LOG: {state['action']} | {state['subject']}")
    return {}


# ---- STEP 8: ROUTER AND GRAPH ----


def route_after_decision(state: EmailState):
    if state["action"] == "draft_reply":
        return "draft_reply"
    if state["action"] == "flag_for_review":
        return "flag_for_review"
    return "end"


def build_graph(classify_fn=classify_email, draft_fn=draft_reply):
    builder = StateGraph(EmailState)
    builder.add_node("classify", classify_fn)
    builder.add_node("decide", decide_action)
    builder.add_node("draft_reply", draft_fn)
    builder.add_node("flag_for_review", flag_for_review)
    builder.add_node("log_result", log_result)

    builder.add_edge(START, "classify")
    builder.add_edge("classify", "decide")
    builder.add_conditional_edges(
        "decide",
        route_after_decision,
        {
            "draft_reply": "draft_reply",
            "flag_for_review": "flag_for_review",
            "end": "log_result",
        },
    )
    builder.add_edge("draft_reply", "log_result")
    builder.add_edge("flag_for_review", "log_result")
    builder.add_edge("log_result", END)
    return builder.compile()


graph = build_graph()


def make_initial_state(email_data: dict) -> EmailState:
    return {
        "sender": email_data["sender"],
        "subject": email_data["subject"],
        "body": email_data["body"],
        "intent": "",
        "urgency": "",
        "needs_reply": False,
        "summary": "",
        "email_context": "",
        "draft_reply": "",
        "action": "",
    }


def run_streamed(workflow, initial_state: EmailState) -> EmailState:
    """Practice Task 1: Run via graph.stream, printing each node name as it runs."""
    print("\n🚀 Starting LangGraph (stream)...\n")
    final_state = dict(initial_state)
    nodes_ran = []
    for step in workflow.stream(initial_state):
        node_names = list(step.keys())
        nodes_ran.extend(node_names)
        print("Ran node:", node_names)
        for updates in step.values():
            if updates:
                final_state.update(updates)

    print("\n" + "=" * 60)
    print("FINAL RESULT")
    print("=" * 60)
    print("Nodes ran:", nodes_ran)
    print("Intent:", final_state["intent"])
    print("Urgency:", final_state["urgency"])
    print("Needs reply:", final_state["needs_reply"])
    print("Action:", final_state["action"])
    if final_state["draft_reply"]:
        print("\nDraft:")
        print(final_state["draft_reply"])
    print("=" * 60)
    return final_state


def run_demo():
    """Offline demo exercising all 4 routes (draft, flag, receipt, newsletter) + hardened parser."""
    samples = [
        (
            {
                "sender": "billing@example.com",
                "subject": "Invoice confirmation needed",
                "body": "Please confirm receipt of invoice #806.",
            },
            "**Intent:** Invoice notification\n**Urgency:** Medium\n**Needs Reply:** Yes.\n**Summary:** Confirm invoice #806.",
        ),
        (
            {
                "sender": "alerts@example.com",
                "subject": "URGENT: Server down",
                "body": "Production server is unresponsive.",
            },
            "Intent: Incident alert\nUrgency: High\nNeeds Reply: Yes\nSummary: Production server is down.",
        ),
        (
            {
                "sender": "news@example.com",
                "subject": "URGENT Weekly Tech Newsletter",
                "body": "Top 5 stories this week!",
            },
            "Intent: Weekly newsletter\nUrgency: High\nNeeds Reply: Yes\nSummary: Weekly tech digest.",
        ),
        (
            {
                "sender": "receipts@example.com",
                "subject": "Hostel fee receipt",
                "body": "Your payment has been received.",
            },
            "Intent: Receipt notification\nUrgency: Low\nNeeds Reply: No\nSummary: Hostel fee receipt for October.",
        ),
    ]

    for idx, (email_data, fake_llm_reply) in enumerate(samples, start=1):
        print(f"\n{'#' * 60}\nDEMO CASE {idx}: {email_data['subject']}\n{'#' * 60}")
        demo_graph = build_graph(
            classify_fn=lambda state, reply=fake_llm_reply: parse_reply(reply),
            draft_fn=lambda state: {"draft_reply": f"Hi, thank you for your email regarding '{state['subject']}'. I have received it."},
        )
        run_streamed(demo_graph, make_initial_state(email_data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LangGraph Email Triage Workflow")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run offline demo scenarios without Gmail or Gemini credentials.",
    )
    args = parser.parse_args()

    if args.demo:
        run_demo()
    else:
        email_data = get_latest_email()
        print("FROM:   ", email_data["sender"])
        print("SUBJECT:", email_data["subject"])
        run_streamed(graph, make_initial_state(email_data))
