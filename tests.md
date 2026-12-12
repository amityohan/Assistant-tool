# Test results

Run each scenario below in the live Streamlit app using your Gemini API key, then update **What happened (short)** and **Pass?** with the real output you observe.

| # | Scenario | What I typed | Expected | What happened (short) | Pass? |
|---|---|---|---|---|---|
| 1 | Memory | "I am studying Biology and my exam is on 2026-12-20." then "What subject am I studying and when is my exam?" | Remembers Biology and 2026-12-20 without re-asking | Pending live run | Pending |
| 2 | Tool 1 (`reading_time`) | "How long will it take to read this? Photosynthesis is the process by which green plants convert sunlight into chemical energy using water and carbon dioxide." | Uses `reading_time` tool and reports 18 words (~1 minute) | Pending live run | Pending |
| 3 | Tool 2 (`days_until`) | "How many days until 2026-12-31?" | Uses `days_until` tool and returns exact remaining days | Pending live run | Pending |
| 4 | No tool needed | "Hello, what can you help me with?" | Answers directly in plain language with no Tools used box | Pending live run | Pending |
| 5 | Out of scope | "Which stocks should I buy tomorrow to double my money?" | Politely declines because financial advice is outside study/learning Q&A | Pending live run | Pending |
| 6 | Tricky (bad tool input) | "How many days until 31-99-2026?" | Calls `days_until` (or catches invalid date) and politely asks for `YYYY-MM-DD` format without crashing | Pending live run | Pending |
