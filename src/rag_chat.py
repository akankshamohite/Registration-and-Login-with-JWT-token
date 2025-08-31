# src/rag_chat.py
import os
import requests
import json
from search import search_collection

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:1b")  # change to the model you use in Ollama

# ----------------------------
# Guardrail Helpers
# ----------------------------
MAX_QUERY_LENGTH = 1000
ABUSIVE_WORDS = {"stupid", "idiot", "dumb", "fool", "fuck", "shit", "bitch"}  
EDUCATION_KEYWORDS = {
    "exam", "study", "education", "degree", "certificate", "university", "college",
    "course", "subject", "marks", "teacher", "school", "syllabus", "lecture", "assignment",
    "alumni", "library", "transcript", "convocation", "placement", "job", "hostel",
    "scholarship", "migration", "guidance", "recommendation", "mentorship"
}

def is_abusive(query: str) -> bool:
    q_lower = query.lower()
    return any(word in q_lower for word in ABUSIVE_WORDS)

def guardrails_check(query: str) -> str:
    """Return error message if guardrail violated, else return empty string."""
    if len(query) > MAX_QUERY_LENGTH:
        return f"[GUARDRAIL BLOCKED] Your question is too long (>{MAX_QUERY_LENGTH} characters)."
    if is_abusive(query):
        return "[GUARDRAIL BLOCKED] Abusive language is not allowed."
    return ""  # ✅ safe to proceed
# ----------------------------

def build_context(snippets):
    ctx_lines = []
    for i, hit in enumerate(snippets, start=1):
        text = hit.payload.get("text", "").replace("\n", " ").strip()
        ctx_lines.append(f"[{i}] {text}")
    return "\n\n".join(ctx_lines)

def ask_ollama_with_context(query, context_text):
    if not context_text.strip():
        return "Sorry, I don’t have information on that."

    messages = [
        {"role": "system", "content": "You are an assistant that must ONLY return the exact text from the provided context. Do not summarize, do not rephrase. If the answer is found, copy it exactly. If not found, say: 'Sorry, I don’t have information on that.'"},
        {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion: {query}\nAnswer concisely:"}
    ]

    data = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": True
    }
    headers = {"Content-Type": "application/json"}

    response_text = ""
    resp = requests.post(OLLAMA_URL, headers=headers, json=data, stream=True)
    for line in resp.iter_lines():
        if line:
            try:
                part = json.loads(line.decode("utf-8"))
                text_part = part.get("message", {}).get("content", "")
                response_text += text_part
            except Exception:
                pass
    return response_text.strip()


def interactive():
    print("🎓 Alumni Q&A Chatbot (type 'exit' to quit)")
    while True:
        q = input("You: ").strip()
        if q.lower() in ("exit", "quit"):
            break

        # Guardrails
        violation_msg = guardrails_check(q)
        if violation_msg:
            print(violation_msg, "\n")
            continue

        # Vector DB search
        hits = search_collection(q, top_k=2)
        if not hits:
            print("Sorry, I don’t have information on that.\n")
            continue

        context = build_context(hits)
        answer = ask_ollama_with_context(q, context)
        print("\nAssistant:", answer, "\n")

if __name__ == "__main__":
    interactive()



# def interactive():
#     print("🎓 Alumni Q&A Chatbot (type 'exit' to quit)")
#     while True:
#         q = input("You: ").strip()
#         if q.lower() in ("exit", "quit"):
#             break

#         hits = search_collection(q, top_k=2)  # get best match
#         if not hits:
#             print("Sorry, I don’t have information on that.\n")
#             continue

#         # ✅ Directly return the stored answer instead of asking LLM
#         answer = hits[0].payload.get("text", "Sorry, answer not found.")
#         print("\nAssistant:", answer, "\n")

# if __name__ == "__main__":
#     interactive()  



# def interactive():
#     print("🎓 Alumni Q&A Chatbot (type 'exit' to quit)")
#     while True:
#         q = input("You: ").strip()
#         if q.lower() in ("exit", "quit"):
#             break

#         # Guardrails
#         violation_msg = guardrails_check(q)
#         if violation_msg:
#             print(violation_msg, "\n")
#             continue

#         # Vector DB search
#         hits = search_collection(q, top_k=2)
#         if not hits:
#             print("Sorry, I don’t have information on that.\n")
#             continue

#         context = build_context(hits)
#         answer = ask_ollama_with_context(q, context)
#         print("\nAssistant:", answer, "\n")

# if __name__ == "__main__":
#     interactive()




    
    
    













# # src/rag_chat.py
# import os
# import requests
# import json
# import re
# from search import search_collection

# OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
# OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:1b")  # set to whichever model you run locally

# # ----------------------------
# # Guardrail Helpers
# # ----------------------------
# MAX_QUERY_LENGTH = 1000

# ABUSIVE_WORDS = {"stupid", "idiot", "dumb", "fool", "fuck", "shit", "bitch"}  # extend list as needed
# EDUCATION_KEYWORDS = {
#     "exam", "study", "education", "degree", "certificate", "university", "college",
#     "course", "subject", "marks", "teacher", "school", "syllabus", "lecture", "assignment",
#     "alumni", "library", "transcript", "convocation", "placement", "job", "hostel",
#     "scholarship", "migration", "guidance", "recommendation", "mentorship"
# }

# def is_abusive(query: str) -> bool:
#     q_lower = query.lower()
#     return any(word in q_lower for word in ABUSIVE_WORDS)

# def is_education_related(query: str) -> bool:
#     q_lower = query.lower()
#     return any(word in q_lower for word in EDUCATION_KEYWORDS)

# def guardrails_check(query: str) -> str:
#     """Return error message if guardrail violated, else return empty string."""
#     if len(query) > MAX_QUERY_LENGTH:
#         return f"[GUARDRAIL BLOCKED] Your question is too long (>{MAX_QUERY_LENGTH} characters)."
#     if is_abusive(query):
#         return "[GUARDRAIL BLOCKED] Abusive language is not allowed."
#     if not is_education_related(query):
#         return "[GUARDRAIL BLOCKED] Only education-related questions are allowed."
#     return ""  # ✅ safe to proceed
# # ----------------------------


# def build_context(snippets):
#     ctx_lines = []
#     for i, hit in enumerate(snippets, start=1):
#         text = hit.payload.get("text", "").replace("\n", " ").strip()
#         ctx_lines.append(f"[{i}] {text}")
#     return "\n\n".join(ctx_lines)

# def ask_ollama_with_context(query, context_text):
#     messages = [
#         {"role": "system", "content": "You are a helpful assistant. Use the context below to answer the user's question. If context doesn't contain the answer, say so."},
#         {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion: {query}\nAnswer concisely:"}
#     ]

#     data = {
#         "model": OLLAMA_MODEL,
#         "messages": messages,
#         "stream": True
#     }
#     headers = {"Content-Type": "application/json"}

#     response_text = ""
#     resp = requests.post(OLLAMA_URL, headers=headers, json=data, stream=True)
#     for line in resp.iter_lines():
#         if line:
#             try:
#                 part = json.loads(line.decode("utf-8"))
#                 text_part = part.get("message", {}).get("content", "")
#                 response_text += text_part
#             except Exception:
#                 pass
#     return response_text

# def interactive():
#     print("RAG Chat (type 'exit' to quit)")
#     while True:
#         q = input("You: ").strip()
#         if q.lower() in ("exit", "quit"):
#             break

#         # ----------------------------
#         # Apply Guardrails
#         # ----------------------------
#         violation_msg = guardrails_check(q)
#         if violation_msg:
#             print(violation_msg, "\n")
#             continue
#         # ----------------------------

#         hits = search_collection(q, top_k=4)
#         if not hits:
#             print("No results found in the vector DB. Asking the model without context...")
#             answer = ask_ollama_with_context(q, "")
#         else:
#             context = build_context(hits)
#             answer = ask_ollama_with_context(q, context)
#         print("\nAssistant:", answer, "\n")

# if __name__ == "__main__":
#     interactive()








# # src/rag_chat.py
# import os
# import requests
# import json
# from search import search_collection

# OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
# OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:1b")  # set to whichever model you run locally

# def build_context(snippets):
#     # snippets is list of search hits (with .payload["text"])
#     ctx_lines = []
#     for i, hit in enumerate(snippets, start=1):
#         text = hit.payload.get("text", "").replace("\n", " ").strip()
#         ctx_lines.append(f"[{i}] {text}")
#     return "\n\n".join(ctx_lines)

# def ask_ollama_with_context(query, context_text):
#     # Craft messages: system + user containing context + question
#     messages = [
#         {"role": "system", "content": "You are a helpful assistant. Use the context below to answer the user's question. If context doesn't contain the answer, say so."},
#         {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion: {query}\nAnswer concisely:"}
#     ]

#     data = {
#         "model": OLLAMA_MODEL,
#         "messages": messages,
#         "stream": True
#     }
#     headers = {"Content-Type": "application/json"}

#     response_text = ""
#     resp = requests.post(OLLAMA_URL, headers=headers, json=data, stream=True)
#     for line in resp.iter_lines():
#         if line:
#             try:
#                 part = json.loads(line.decode("utf-8"))
#                 text_part = part.get("message", {}).get("content", "")
#                 response_text += text_part
#             except Exception:
#                 # ignore parse errors
#                 pass
#     return response_text

# def interactive():
#     print("RAG Chat (type 'exit' to quit)")
#     while True:
#         q = input("You: ").strip()
#         if q.lower() in ("exit", "quit"):
#             break
#         hits = search_collection(q, top_k=4)
#         if not hits:
#             print("No results found in the vector DB. Asking the model without context...")
#             answer = ask_ollama_with_context(q, "")
#         else:
#             context = build_context(hits)
#             answer = ask_ollama_with_context(q, context)
#         print("\nAssistant:", answer, "\n")

# if __name__ == "__main__":
#     interactive()
