# StudyBuddy Q&A

**Live app:** `<YOUR-DEPLOYED-URL>` *(paste your own free Gemini key in the sidebar)*

## Topic and user
StudyBuddy Q&A is a simple study and reading Q&A assistant for students and learners. It answers study questions in plain language, remembers the current conversation, and uses offline Python tools for exact reading-time estimates, exam countdowns, and quick arithmetic.

## My tools
| Tool | What it does | Example question that uses it |
|---|---|---|
| `reading_time` | Counts words and estimates reading time (at 200 WPM) for pasted study notes or paragraphs. | "How long will it take to read this paragraph?" |
| `days_until` | Calculates the exact number of days remaining until (or passed since) a `YYYY-MM-DD` exam or deadline date. | "How many days until 2026-12-31?" |
| `calculator` *(starter)* | Safely evaluates basic arithmetic expressions (`+ - * / ** %`). | "What is 12 * (3 + 4)?" |
| `today` *(starter)* | Returns today's date in `YYYY-MM-DD` format. | "What is today's date?" |

## What it will not do
- It declines requests outside study, reading, and learning (such as medical, legal, or financial advice, celebrity gossip, or private personal data).
- It never guesses when given invalid tool input (like a malformed date or empty text) — it explains the format needed instead.
- It never saves or prints the visitor's Gemini API key.

## Test results
See [tests.md](tests.md) for the 6 test scenarios. *(Update this line with `N of 6 passed` and any failures/fixes after running the live app.)*

## My answers
1. **In my own words: what happens between a user's question and the answer, when a tool is used?**
   When the user asks a question, `run_turn` sends the system prompt, recent chat history, and the new message to Gemini with the list of available tools attached. If Gemini decides a tool is needed, it returns a tool call request with the tool name and arguments instead of a final answer. Our Python loop runs that tool locally, appends the tool's string result back to the message list as a `ToolMessage`, and calls Gemini again so it can write a clear final answer using the real result.
2. **How does my assistant remember the conversation, and what is its limit?**
   Streamlit stores the conversation's `HumanMessage` and `AIMessage` objects in `st.session_state.history`, and `run_turn` sends the recent history back to Gemini on every new turn. Its limit is `MAX_HISTORY = 10` messages (about 5 user/assistant turns), so older messages drop off once the chat gets longer, and clearing the chat or refreshing the browser session resets memory completely.
