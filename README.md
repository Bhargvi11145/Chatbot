# Inventory Chatbot — LangChain & LangGraph

Python re-implementation of an n8n workflow. Original n8n flow:

```
When chat message received -> AI Agent (Gemini + Simple Memory + Get Inventory tool)
```

Two versions of the same logic:
- `langchain-version/` — uses LangChain's tool-calling agent
- `langgraph-version/` — same logic as an explicit graph (agent -> tools -> agent -> end)

## 1. Setup

```bash
cd inventory-chatbot/langchain-version   # or langgraph-version
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
```

## 2. Get a Gemini API key

https://aistudio.google.com/app/apikey — copy it into `.env` as `GOOGLE_API_KEY`.

## 3. Connect to your Google Sheet (this is the new part vs. the resume analyzer)

n8n used your logged-in Google account to read the sheet. In plain Python we
use a "service account" instead — think of it as a robot Google account
that's only allowed to read that one sheet.

1. Go to https://console.cloud.google.com/
2. Create a new project (or use an existing one).
3. In the search bar, enable **Google Sheets API** and **Google Drive API**.
4. Go to "APIs & Services" -> "Credentials" -> "Create Credentials" ->
   "Service account". Give it any name, click through, then "Done".
5. Click on the service account you just created -> "Keys" tab ->
   "Add Key" -> "Create new key" -> JSON. This downloads a `.json` file.
6. Rename that file to `credentials.json` and put it inside this
   project folder (same folder as `main.py`).
7. Open `credentials.json`, find the `"client_email"` field — it looks like
   `something@project-id.iam.gserviceaccount.com`.
8. Open your Google Sheet (the inventory one), click "Share", and share it
   with that email address (Viewer access is enough).
9. Copy your sheet's ID from its URL:
   `https://docs.google.com/spreadsheets/d/THIS_PART_IS_THE_ID/edit`
   Paste it into `.env` as `GOOGLE_SHEET_ID`.

## 4. Run it

```bash
python main.py
```

Type messages like a chat. Type `exit` to quit. The bot remembers the last
10 exchanges and will look up your sheet whenever you ask about stock/items.

## How each n8n node maps to code

| n8n node                      | Code equivalent                              |
|--------------------------------|-----------------------------------------------|
| When chat message received     | `input()` loop in `main()`                    |
| Google Gemini Chat Model       | `ChatGoogleGenerativeAI(...)`                 |
| Simple Memory (window: 10)     | `chat_history` / `messages` list, capped      |
| Get Inventory (Google Sheets)  | `get_inventory()` tool function               |
| AI Agent                       | `create_tool_calling_agent` / LangGraph nodes |
