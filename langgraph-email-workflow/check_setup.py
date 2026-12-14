import os
from dotenv import load_dotenv

load_dotenv()

from langgraph.graph import StateGraph, START, END  # noqa: E402
from langchain_google_genai import ChatGoogleGenerativeAI  # noqa: E402

print("LangGraph imported")
print("Gemini key found:", bool(os.getenv("GOOGLE_API_KEY")))
print("Gmail address found:", bool(os.getenv("GMAIL_ADDRESS")))
print("Gmail app password found:", bool(os.getenv("GMAIL_APP_PASSWORD")))
