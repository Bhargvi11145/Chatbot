"""
Inventory Chatbot - LangChain version
Replicates the n8n workflow:
  When chat message received
    -> AI Agent (Gemini + Simple Memory + Get Inventory tool)
"""

import os
from dotenv import load_dotenv

import gspread
from google.oauth2.service_account import Credentials

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.tools import tool
from langchain_core.messages import HumanMessage, AIMessage

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]


# ---------- 1. Tool: Get Inventory (same as n8n's "Get Inventory" Google Sheets node) ----------
@tool
def get_inventory(query: str = "") -> str:
    """Look up inventory items from the Google Sheet.
    Pass an item name to search for it, or leave empty to get the full list."""
    creds = Credentials.from_service_account_file(
        os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE"), scopes=SCOPES
    )
    client = gspread.authorize(creds)
    sheet = client.open_by_key(os.getenv("GOOGLE_SHEET_ID")).sheet1
    records = sheet.get_all_records()

    if not query:
        return str(records)

    matches = [r for r in records if query.lower() in str(r).lower()]
    return str(matches) if matches else "No matching inventory found."


# ---------- 2. Build the AI Agent (same as n8n's "AI Agent" + "Google Gemini Chat Model") ----------
def build_agent():
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        temperature=0,
    )

    tools = [get_inventory]

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a helpful assistant that can answer questions about inventory. "
                "Use the get_inventory tool whenever the user asks about stock, quantity, "
                "or specific items.",
            ),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )

    agent = create_tool_calling_agent(llm, tools, prompt)
    executor = AgentExecutor(agent=agent, tools=tools, verbose=False)
    return executor


# ---------- 3. Chat loop with memory (same as n8n's "Simple Memory", last 10 messages) ----------
def main():
    executor = build_agent()
    chat_history = []
    MAX_EXCHANGES = 10  # matches n8n's contextWindowLength: 10

    print("Inventory Chatbot (type 'exit' to quit)\n")

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("exit", "quit"):
            break

        result = executor.invoke({"input": user_input, "chat_history": chat_history})
        answer = result["output"]
        print(f"Bot: {answer}\n")

        chat_history.append(HumanMessage(content=user_input))
        chat_history.append(AIMessage(content=answer))
        chat_history = chat_history[-MAX_EXCHANGES * 2:]


if __name__ == "__main__":
    main()
