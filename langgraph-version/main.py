"""
Inventory Chatbot - LangGraph version
Same workflow as the LangChain version, built as an explicit graph:

  agent --(if a tool call is needed)--> tools --> agent --(otherwise)--> END
"""

import os
from typing import Annotated
from typing_extensions import TypedDict

from dotenv import load_dotenv
import gspread
from google.oauth2.service_account import Credentials

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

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


tools = [get_inventory]

llm = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0,
).bind_tools(tools)


# ---------- 2. The "state" flowing through the graph (this IS the memory) ----------
class ChatState(TypedDict):
    messages: Annotated[list, add_messages]


# ---------- 3. Node: AI Agent (decides to answer directly or call a tool) ----------
def agent_node(state: ChatState) -> ChatState:
    response = llm.invoke(state["messages"])
    return {"messages": [response]}


# ---------- 4. Decide where to go next: tools, or stop ----------
def should_continue(state: ChatState) -> str:
    last_message = state["messages"][-1]
    if getattr(last_message, "tool_calls", None):
        return "tools"
    return END


# ---------- 5. Build the graph (LangGraph equivalent of the n8n canvas) ----------
def build_graph():
    graph = StateGraph(ChatState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()


# ---------- 6. Chat loop (memory = the growing messages list, capped at last 10 exchanges) ----------
def main():
    app = build_graph()
    messages = []
    MAX_EXCHANGES = 10  # matches n8n's contextWindowLength: 10

    print("Inventory Chatbot - LangGraph version (type 'exit' to quit)\n")

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("exit", "quit"):
            break

        messages.append(HumanMessage(content=user_input))
        messages = messages[-MAX_EXCHANGES * 2:]

        result = app.invoke({"messages": messages})
        messages = result["messages"]

        bot_reply = messages[-1].content
        print(f"Bot: {bot_reply}\n")


if __name__ == "__main__":
    main()
