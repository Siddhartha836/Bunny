from database.db import get_chat_history, add_chat_msg, get_all_memories, add_memory

def get_formatted_context(limit=15):
    """Retrieves chat history and formats it for LLM ingestion."""
    raw_history = get_chat_history(limit=limit)
    formatted = []
    for msg in raw_history:
        formatted.append({
            "role": msg["role"],
            "parts": [{"text": msg["content"]}]
        })
    return formatted

def store_message(role: str, content: str):
    """Saves a message to the SQLite chat log database."""
    add_chat_msg(role, content)

def store_fact(fact: str):
    """Saves a facts/memory to the SQLite database (e.g. 'user college is LPU')."""
    add_memory(fact)

def load_all_facts() -> list[str]:
    """Retrieves all stored facts from the SQLite database."""
    return get_all_memories()
