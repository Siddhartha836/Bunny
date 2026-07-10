import json
import os
import sys
import threading
import webbrowser
import asyncio

# Globals for high-risk action permissions
PENDING_APPROVALS = {}
ACTIVE_WEBSOCKET = None

def send_ws_event(payload: dict):
    global ACTIVE_WEBSOCKET
    if ACTIVE_WEBSOCKET:
        try:
            # Safely trigger send from executor thread
            loop = asyncio.get_event_loop()
            asyncio.run_coroutine_threadsafe(ACTIVE_WEBSOCKET.send_json(payload), loop)
        except Exception as e:
            print(f"Failed to send WS event: {str(e)}")

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import modules
from automation.system import get_system_stats
from database.db import clear_chat_history, get_chat_history
from llm.brain import generate_response, load_settings, SETTINGS_PATH
from voice.tts import speak_text

app = FastAPI(title="Bunny AI Agent Backend")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SettingsSchema(BaseModel):
    llm_provider: str
    ollama_model: str
    gemini_api_key: str
    voice_pack: str
    safe_mode: bool

# API ENDPOINTS
@app.get("/api/status")
def api_get_status():
    return get_system_stats()

@app.get("/api/settings")
def api_get_settings():
    return load_settings()

@app.post("/api/settings")
def api_save_settings(settings: SettingsSchema):
    try:
        config = settings.model_dump()
        
        # Add voice_name mapping based on voice_pack
        voice_map = {
            "Cute Girl": "en-US-JennyNeural",
            "Calm Girl": "en-US-AriaNeural",
            "Anime Girl": "ja-JP-NanamiNeural",
            "Young Boy": "en-US-AnaNeural",
            "Deep Voice": "en-US-GuyNeural",
            "Robot": "en-US-SteffanNeural"
        }
        config["voice_name"] = voice_map.get(settings.voice_pack, "en-US-JennyNeural")
        config["ollama_url"] = "http://localhost:11434"
        config["gemini_model"] = "gemini-2.5-flash"
        
        os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        with open(SETTINGS_PATH, "w") as f:
            json.dump(config, f, indent=2)
        return {"status": "success", "message": "Settings saved successfully."}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.post("/api/chat/clear")
def api_clear_chat():
    clear_chat_history()
    return {"status": "success"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("[WS] Client connected.")
    
    global ACTIVE_WEBSOCKET
    ACTIVE_WEBSOCKET = websocket
    
    try:
        while True:
            # Receive text data
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
                continue
                
            if message.get("type") == "confirm_permission":
                app_id = message.get("approval_id")
                approved = message.get("approved", False)
                print(f"[WS] Received permission response for {app_id}: {approved}")
                if app_id in PENDING_APPROVALS:
                    PENDING_APPROVALS[app_id]["approved"] = approved
                    PENDING_APPROVALS[app_id]["event"].set()
                continue
                
            if message.get("type") == "chat_message":
                user_text = message.get("content", "")
                voice_enabled = message.get("voice", True)
                
                print(f"[WS] Received prompt: {user_text}")
                
                # Fetch recent DB history and format it for the brain
                # Convert SQLite output to LLM brain format
                raw_history = get_chat_history(limit=15)
                history = []
                for msg in raw_history:
                    # Translate database role names to Gemini API formats
                    role_map = {"user": "user", "bunny": "model"}
                    ui_role = role_map.get(msg["role"], "user")
                    history.append({
                        "role": ui_role,
                        "parts": [{"text": msg["content"]}]
                    })
                
                # We need to save the user message to history
                from database.db import add_chat_msg
                add_chat_msg("user", user_text)
                
                loop = asyncio.get_running_loop()

                # Define a tool callback to notify UI when a function runs
                def tool_call_callback(func_name, func_args):
                    asyncio.run_coroutine_threadsafe(
                        websocket.send_json({
                            "type": "tool_start",
                            "name": func_name,
                            "arguments": func_args
                        }),
                        loop
                    )
                    
                # Generate reply and capture execution
                try:
                    # Generate response will run tool executes synchronously
                    # and call tool_call_callback on tool calls.
                    # We run this in an executor thread to avoid blocking the main server thread
                    reply, updated_history = await loop.run_in_executor(
                        None,
                        generate_response,
                        user_text,
                        history,
                        tool_call_callback
                    )
                except Exception as e:
                    reply = f"System Error processing prompt: {str(e)}"
                    print(f"Error generating response: {str(e)}")
                
                # Save Bunny response to SQLite
                add_chat_msg("bunny", reply)
                
                # Send text response
                await websocket.send_json({
                    "type": "chat_response",
                    "content": reply
                })
                
                # Synthesize TTS in a separate background thread so it doesn't block the chat
                if voice_enabled:
                    settings = load_settings()
                    voice_pack = settings.get("voice_pack", "Cute Girl")
                    threading.Thread(
                        target=speak_text,
                        args=(reply, voice_pack),
                        daemon=True
                    ).start()
                    
    except WebSocketDisconnect:
        print("[WS] Client disconnected.")
    except Exception as e:
        print(f"[WS] Error: {str(e)}")

# Mount static GUI files
GUI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gui")
os.makedirs(GUI_DIR, exist_ok=True)
app.mount("/", StaticFiles(directory=GUI_DIR, html=True), name="gui")

# Launch function
def open_browser():
    # Wait for server to start, then open browser
    import time
    time.sleep(1.5)
    print("\n--------------------------------------------------")
    print("Bunny AI Agent Dashboard is ready!")
    print("Opening browser at http://127.0.0.1:8000 ...")
    print("--------------------------------------------------\n")
    webbrowser.open("http://127.0.0.1:8000")

def start_localtunnel():
    import subprocess
    import time
    time.sleep(2.5)
    print("Initializing public tunnel...")
    try:
        proc = subprocess.Popen(
            ["npx", "tmole", "8000"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=True
        )
        for line in iter(proc.stdout.readline, ""):
            line_str = line.strip()
            if "tunnelmole.net" in line_str and "https://" in line_str:
                parts = line_str.split()
                url_str = None
                for p in parts:
                    if p.startswith("https://") and "tunnelmole.net" in p:
                        url_str = p.strip()
                        break
                if url_str:
                    print("\n==================================================")
                    print("BUNNY IS LIVE ON THE INTERNET!")
                    print(f"Public URL: {url_str}")
                    print("==================================================\n")
                    
                    try:
                        with open("public_url.txt", "w") as f:
                            f.write(url_str)
                    except Exception:
                        pass
                    break
    except Exception as e:
        print(f"Failed to start public tunnel: {str(e)}")

def start_clipboard_monitor():
    import pyperclip
    import time
    from database.db import add_clipboard_entry
    print("[CLIPBOARD] Starting clipboard monitor background thread...")
    while True:
        try:
            text = pyperclip.paste()
            if text and text.strip():
                add_clipboard_entry(text.strip())
        except Exception:
            pass
        time.sleep(1.5)

if __name__ == "__main__":
    import uvicorn
    # Start browser trigger
    threading.Thread(target=open_browser, daemon=True).start()
    # Start public tunnel trigger
    threading.Thread(target=start_localtunnel, daemon=True).start()
    # Start clipboard listener trigger
    threading.Thread(target=start_clipboard_monitor, daemon=True).start()
    
    # Run server
    uvicorn.run("app:app", host="127.0.0.1", port=8000, log_level="info", ws_ping_interval=None, ws_ping_timeout=None)
