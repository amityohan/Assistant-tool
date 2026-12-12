"""Your assistant's tools. A tool is a normal Python function with
a clear docstring and typed inputs. The model reads the docstring to decide
when to use it. Add your own tools at the bottom and list them in TOOLS."""
import ast
import operator
from datetime import date, datetime

from langchain_core.tools import tool

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.Mod: operator.mod,
}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("that power is too large")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("only numbers and + - * / ** % are allowed")


@tool
def calculator(expression: str) -> str:
    """Calculate a maths expression such as '12 * (3 + 4)'. Use it for any arithmetic."""
    try:
        return str(_eval(ast.parse(expression, mode="eval").body))
    except Exception as e:
        return f"Could not calculate: {e}"


@tool
def today() -> str:
    """Return today's date. Use it when the answer depends on the current date."""
    return date.today().isoformat()


# ---- CUSTOM TOOLS ----


@tool
def reading_time(text: str) -> str:
    """Estimate reading time and word count for a piece of text. Use it when the user pastes notes, paragraphs, or study text and asks how long it takes to read or how many words it has."""
    cleaned = text.strip()
    if not cleaned:
        return "Please provide some non-empty text so I can calculate the word count and reading time."
    words = len(cleaned.split())
    minutes = max(1, round(words / 200))
    return f"{words} word(s) — about {minutes} minute(s) to read at 200 words per minute."


@tool
def days_until(target_date: str) -> str:
    """Count the exact number of days from today until a target date in YYYY-MM-DD format. Use it when the user asks how many days are left until an exam, assignment, or study deadline."""
    cleaned = target_date.strip()
    if not cleaned:
        return "Please provide a date in YYYY-MM-DD format (for example, 2026-12-25)."
    try:
        target = datetime.strptime(cleaned, "%Y-%m-%d").date()
    except ValueError:
        return f"Invalid date '{target_date}'. Please use YYYY-MM-DD format (for example, 2026-12-25)."

    delta = (target - date.today()).days
    if delta > 0:
        return f"{delta} day(s) remaining until {target.isoformat()}."
    if delta == 0:
        return f"{target.isoformat()} is today!"
    return f"{target.isoformat()} was {abs(delta)} day(s) ago."


TOOLS = [calculator, today, reading_time, days_until]
