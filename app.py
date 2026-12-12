import streamlit as st

import assistant_core

st.set_page_config(page_title="StudyBuddy Q&A", page_icon="📚")
st.title("📚 StudyBuddy Q&A")
st.caption(
    "A simple study & reading Q&A assistant. Bring your own Gemini key — "
    "your key stays in this browser session and is never saved."
)

api_key = st.sidebar.text_input(
    "Your Gemini API key",
    type="password",
    help="Get a free key at aistudio.google.com.",
)
if st.sidebar.button("Clear chat"):
    st.session_state.pop("chat", None)
    st.session_state.pop("history", None)
    st.session_state.pop("pending_prompt", None)

st.sidebar.markdown("---")
st.sidebar.subheader("Available Tools")
st.sidebar.markdown(
    "- **reading_time**: Word count & reading time for study text\n"
    "- **days_until**: Days left until an exam or deadline (`YYYY-MM-DD`)\n"
    "- **calculator**: Exact arithmetic\n"
    "- **today**: Current date"
)

st.sidebar.subheader("Try a Quick Prompt")
sample_prompts = [
    "Hello, what can you help me with?",
    "How many days until 2026-12-31?",
    "How long will it take to read this? Photosynthesis is the process by which green plants convert sunlight into chemical energy using water and carbon dioxide.",
]
for idx, prompt_text in enumerate(sample_prompts):
    if st.sidebar.button(prompt_text[:45] + ("..." if len(prompt_text) > 45 else ""), key=f"sample_{idx}"):
        st.session_state.pending_prompt = prompt_text

if not api_key:
    st.info("Paste your Gemini API key in the sidebar to start.")
    st.stop()

if "chat" not in st.session_state:
    st.session_state.chat = []      # what the page shows: (role, text, tools_used)
    st.session_state.history = []   # what the model remembers: message objects

for role, text, used in st.session_state.chat:
    with st.chat_message(role):
        st.write(text)
        if used:
            with st.expander("Tools used"):
                for u in used:
                    st.markdown(f"**{u['tool']}** with `{u['args']}`")
                    st.caption(f"Result: {u['result'][:300]}")

typed_question = st.chat_input("Ask a study or reading question...")
question = typed_question or st.session_state.pop("pending_prompt", None)

if question:
    st.session_state.chat.append(("user", question, None))
    try:
        llm = assistant_core.make_llm(api_key)
        answer, used, st.session_state.history = assistant_core.run_turn(llm, st.session_state.history, question)
    except Exception as e:
        answer, used = f"Something went wrong ({type(e).__name__}). Check your key and try again in a minute.", []
    st.session_state.chat.append(("assistant", answer, used))
    st.rerun()
