from fastapi import FastAPI
import requests
import sqlite3

from rag import create_vector_db
from search import search_web

app = FastAPI()

# 🔥 Load vector DB
try:
    db = create_vector_db()
except:
    db = None
    print("⚠️ Vector DB failed, continuing without docs")

# 💾 SQLite memory
conn = sqlite3.connect("memory.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS chat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT,
    content TEXT
)
""")
conn.commit()


@app.get("/")
def home():
    return {"message": "Backend Running 🚀"}


@app.get("/ask")
def ask(query: str):

    # 🧠 Save user message
    cursor.execute("INSERT INTO chat (role, content) VALUES (?, ?)", ("user", query))
    conn.commit()

    # 🧠 Load history
    cursor.execute("SELECT role, content FROM chat ORDER BY id DESC LIMIT 6")
    rows = cursor.fetchall()

    history_text = "\n".join([f"{r[0]}: {r[1]}" for r in rows[::-1]])

    # 📂 SAFE RAG
    doc_context = ""
    try:
        if db:
            docs = db.similarity_search(query, k=2)
            doc_context = " ".join([d.page_content for d in docs])
    except Exception as e:
        print("RAG error:", e)

    # 🌐 SAFE WEB
    web_context = ""
    try:
        web_context = search_web(query)
    except Exception as e:
        print("Web error:", e)

    # 🧠 FINAL PROMPT
    final_prompt = f"""
You are a helpful AI assistant.

Use these sources if relevant:
- conversation history
- document data
- web data

----------------
History:
{history_text}

----------------
Docs:
{doc_context}

----------------
Web:
{web_context}

----------------
Question:
{query}

Give a clear answer.
"""

    # 🤖 CALL OLLAMA (WITH TIMEOUT)
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "mistral",
                "prompt": final_prompt,
                "stream": False
            },
            timeout=60
        )

        data = response.json()
        answer = data.get("response", "").strip()

    except Exception as e:
        print("AI error:", e)
        answer = "⚠️ AI failed to respond"

    # 💾 Save AI response
    cursor.execute("INSERT INTO chat (role, content) VALUES (?, ?)", ("ai", answer))
    conn.commit()

    return {
        "answer": answer,
        "sources": {
            "docs_used": len(doc_context) > 0,
            "web_used": len(web_context) > 0
        }
    }