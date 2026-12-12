from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from tools import TOOLS

CHAT_MODEL = "gemini-2.5-flash"
MAX_HISTORY = 10      # how many past messages to send back each time
MAX_STEPS = 4         # how many tool rounds one question may use
SYSTEM_PROMPT = """You are StudyBuddy Q&A, a simple, friendly assistant that helps students and learners answer study, reading, and learning questions in plain language.

Rules you must follow:
1. Use your tools whenever they help (reading_time for word counts and reading time, days_until for counting days to an exam or deadline, calculator for arithmetic, and today for the current date). Do not guess numbers, dates, or counts that a tool can calculate for you.
2. Stay within your scope: answering study, learning, reading comprehension, and exam-prep questions. If a user asks about something clearly outside this topic (such as medical, legal, or financial advice, celebrity gossip, sports betting, or private personal data), politely decline and explain that you only help with study and learning questions.
3. If a tool reports bad or missing input, explain the problem politely and show the user how to fix it instead of guessing.
4. Keep answers clear, concise, and honest. If you are not sure about something, say you are not sure."""


def make_llm(api_key):
    return ChatGoogleGenerativeAI(model=CHAT_MODEL, temperature=0.3, google_api_key=api_key)


def text_of(content):
    """Gemini sometimes returns a list of parts instead of a string."""
    if isinstance(content, str):
        return content
    return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)


def run_turn(llm, history, question, system_prompt=SYSTEM_PROMPT):
    """Answer one question. Returns (answer, tools_used, new_history)."""
    by_name = {t.name: t for t in TOOLS}
    llm_with_tools = llm.bind_tools(TOOLS)
    messages = [SystemMessage(content=system_prompt)] + history[-MAX_HISTORY:] + [HumanMessage(content=question)]
    used = []
    answer = ""
    for _ in range(MAX_STEPS):
        ai = llm_with_tools.invoke(messages)
        messages.append(ai)
        if not ai.tool_calls:
            answer = text_of(ai.content)
            break
        for call in ai.tool_calls:
            tool = by_name.get(call["name"])
            if tool is None:
                result = ToolMessage(content="No such tool.", tool_call_id=call["id"], name=call["name"])
            else:
                try:
                    result = tool.invoke(call)
                except Exception as e:
                    result = ToolMessage(content=f"Tool error: {e}", tool_call_id=call["id"], name=call["name"])
            used.append({"tool": call["name"], "args": call["args"], "result": str(result.content)})
            messages.append(result)
    if not answer:
        answer = "I could not finish that request. Please try asking in a simpler way."
    new_history = (history + [HumanMessage(content=question), AIMessage(content=answer)])[-MAX_HISTORY:]
    return answer, used, new_history
