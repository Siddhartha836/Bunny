import sqlite3
import os

DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DB_DIR, "bunny.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(DB_DIR, exist_ok=True)
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Table for app settings & user preferences
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        
        # Table for chat logs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                role TEXT,
                content TEXT
            )
        """)
        
        # Table for facts & long term memories (e.g. "Remember my college is LPU")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                fact TEXT
            )
        """)

        # Table for structured Personal Knowledge Base (notes, snippets, summaries, passwords hints)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS knowledge_base (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                key TEXT,
                value TEXT,
                category TEXT
            )
        """)

        # Table for Calendar Events, Reminders, and Deadlines
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS calendar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                start_time TEXT,
                end_time TEXT,
                description TEXT
            )
        """)

        # Clipboard Manager Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clipboard_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                content TEXT
            )
        """)

        # Activity Log Table (for learning user patterns)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                action TEXT
            )
        """)

        # Goal Planning Table (for goal-based execution checklists)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS goal_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                goal TEXT,
                steps TEXT, -- JSON array of steps
                status TEXT DEFAULT 'pending'
            )
        """)
        
        # Security Audit Log Table (for tracking user permissions of risky actions)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS security_audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                tool_name TEXT,
                arguments TEXT,
                status TEXT, -- 'approved', 'rejected', 'timeout'
                safe_mode INTEGER
            )
        """)
        
        conn.commit()

def set_preference(key: str, value: str):
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO preferences (key, value) VALUES (?, ?)",
            (key, str(value))
        )
        conn.commit()

def get_preference(key: str, default=None) -> str:
    with get_connection() as conn:
        row = conn.execute("SELECT value FROM preferences WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

def add_chat_msg(role: str, content: str):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_history (role, content) VALUES (?, ?)",
            (role, content)
        )
        conn.commit()

def get_chat_history(limit=50):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT role, content, timestamp FROM chat_history ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
        return [{"role": r["role"], "content": r["content"], "timestamp": r["timestamp"]} for r in reversed(rows)]

def clear_chat_history():
    with get_connection() as conn:
        conn.execute("DELETE FROM chat_history")
        conn.commit()

def add_memory(fact: str):
    with get_connection() as conn:
        conn.execute("INSERT INTO memories (fact) VALUES (?)", (fact,))
        conn.commit()

def get_all_memories():
    with get_connection() as conn:
        rows = conn.execute("SELECT fact FROM memories ORDER BY id DESC").fetchall()
        return [r["fact"] for r in rows]

def search_memories(query: str):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT fact FROM memories WHERE fact LIKE ? ORDER BY id DESC",
            (f"%{query}%",)
        ).fetchall()
        return [r["fact"] for r in rows]

# --- KNOWLEDGE BASE FUNCTIONS ---

def add_knowledge_entry(key: str, value: str, category: str):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO knowledge_base (key, value, category) VALUES (?, ?, ?)",
            (key, value, category)
        )
        conn.commit()

def search_knowledge_entries(query: str, category: str = None):
    with get_connection() as conn:
        if category:
            rows = conn.execute(
                "SELECT key, value, category, timestamp FROM knowledge_base WHERE category = ? AND (key LIKE ? OR value LIKE ?)",
                (category, f"%{query}%", f"%{query}%")
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT key, value, category, timestamp FROM knowledge_base WHERE key LIKE ? OR value LIKE ?",
                (f"%{query}%", f"%{query}%")
            ).fetchall()
        return [{"key": r["key"], "value": r["value"], "category": r["category"], "timestamp": r["timestamp"]} for r in rows]

# --- CALENDAR FUNCTIONS ---

def add_calendar_event(title: str, start_time: str, end_time: str, description: str):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO calendar (title, start_time, end_time, description) VALUES (?, ?, ?, ?)",
            (title, start_time, end_time, description)
        )
        conn.commit()

def get_calendar_events():
    with get_connection() as conn:
        rows = conn.execute("SELECT title, start_time, end_time, description FROM calendar ORDER BY start_time ASC").fetchall()
        return [{"title": r["title"], "start_time": r["start_time"], "end_time": r["end_time"], "description": r["description"]} for r in rows]

# --- CLIPBOARD MANAGER FUNCTIONS ---

def add_clipboard_entry(content: str):
    with get_connection() as conn:
        # Avoid storing exact same content consecutively
        last = conn.execute("SELECT content FROM clipboard_history ORDER BY id DESC LIMIT 1").fetchone()
        if last and last["content"] == content:
            return
        conn.execute("INSERT INTO clipboard_history (content) VALUES (?)", (content,))
        conn.commit()

def get_recent_clipboards(limit=10):
    with get_connection() as conn:
        rows = conn.execute("SELECT content, timestamp FROM clipboard_history ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{"content": r["content"], "timestamp": r["timestamp"]} for r in rows]

# --- ACTIVITY LOGGER (Learning Mode) ---

def log_activity(action: str):
    with get_connection() as conn:
        conn.execute("INSERT INTO activity_log (action) VALUES (?)", (action,))
        conn.commit()

def get_recent_activities(limit=50):
    with get_connection() as conn:
        rows = conn.execute("SELECT action, timestamp FROM activity_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{"action": r["action"], "timestamp": r["timestamp"]} for r in rows]

# --- GOAL PLANNING FUNCTIONS ---

def add_goal_plan(goal: str, steps: list):
    import json
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO goal_plans (goal, steps, status) VALUES (?, ?, 'pending')",
            (goal, json.dumps(steps))
        )
        conn.commit()

def get_active_goal_plans():
    with get_connection() as conn:
        rows = conn.execute("SELECT id, goal, steps, status, timestamp FROM goal_plans WHERE status = 'pending' ORDER BY id DESC").fetchall()
        return [{"id": r["id"], "goal": r["goal"], "steps": r["steps"], "status": r["status"], "timestamp": r["timestamp"]} for r in rows]

def add_security_log(tool_name: str, arguments: str, status: str, safe_mode: bool):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO security_audit_log (tool_name, arguments, status, safe_mode) VALUES (?, ?, ?, ?)",
            (tool_name, arguments, status, 1 if safe_mode else 0)
        )
        conn.commit()

def get_security_logs(limit=50):
    with get_connection() as conn:
        rows = conn.execute("SELECT id, timestamp, tool_name, arguments, status, safe_mode FROM security_audit_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{"id": r["id"], "timestamp": r["timestamp"], "tool_name": r["tool_name"], "arguments": r["arguments"], "status": r["status"], "safe_mode": bool(r["safe_mode"])} for r in rows]

# Initialize database
init_db()
