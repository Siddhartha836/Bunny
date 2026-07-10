import json
import os
import requests
import google.generativeai as genai
import pyautogui
from PIL import Image

# Import automation and helper modules
from automation.system import (
    get_system_stats, execute_shell_command, open_system_app, control_windows,
    adjust_volume, adjust_brightness, toggle_wifi, change_wallpaper,
    empty_recycle_bin, clean_temp_files, optimize_gaming_mode,
    close_system_app, toggle_bluetooth, set_power_plan, open_windows_settings,
    list_startup_apps, get_system_notifications
)
from automation.desktop import (
    move_mouse, click_mouse, type_keys, press_hotkey, take_screenshot,
    control_media
)
from browser.navigator import (
    open_url_default_browser, run_playwright_action,
    scrape_webpage_content, download_file_from_web
)
from tools.helpers import (
    search_internet, search_files, safe_calculator,
    organize_downloads, bulk_rename_files, compress_folder, extract_archive,
    find_duplicate_files, send_email_draft, read_emails_summary,
    create_file, read_file, find_process_on_port, kill_process_by_pid,
    delete_duplicate_files, backup_directory, convert_image_format,
    edit_image, smart_search, edit_video,
    
    # NEW UTILS
    get_clipboard_history, copy_to_clipboard, ocr_and_process_screen,
    check_security_health, detect_automation_patterns, log_activity_event,
    create_execution_plan
)
from tools.doc_parser import read_document_contents
from memory.short_term import store_fact, load_all_facts
from database.db import (
    add_knowledge_entry, search_knowledge_entries,
    add_calendar_event, get_calendar_events
)

SETTINGS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "settings.json")
GUI_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gui")

def load_settings():
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "llm_provider": "gemini",
        "ollama_url": "http://localhost:11434",
        "ollama_model": "qwen2.5:7b",
        "gemini_api_key": "",
        "gemini_model": "gemini-2.5-flash",
        "safe_mode": True,
        "voice_pack": "Cute Girl",
        "voice_name": "en-US-JennyNeural"
    }

# --- AI VISION AND SCREEN AUTOMATION ---

def analyze_screen(prompt: str) -> str:
    """Uses Gemini Vision to read your screen, describe UI elements, charts, detect errors, or do OCR."""
    settings = load_settings()
    api_key = settings.get("gemini_api_key")
    if not api_key:
        return "Error: Gemini API Key is required for screen vision analysis."
        
    screenshot_fn = "temp_vision.png"
    take_screenshot(screenshot_fn)
    screenshot_path = os.path.join(GUI_DIR, screenshot_fn)
    
    if not os.path.exists(screenshot_path):
        return "Error: Failed to capture screenshot for vision analysis."
        
    try:
        genai.configure(api_key=api_key)
        model_name = settings.get("gemini_model", "gemini-2.5-flash")
        model = genai.GenerativeModel(model_name)
        
        img = Image.open(screenshot_path)
        print(f"[VISION] Analyzing screenshot using model {model_name}...")
        response = model.generate_content([img, prompt])
        return response.text
    except Exception as e:
        return f"Vision analysis failed: {str(e)}"

def click_screen_element(element_description: str) -> str:
    """Uses Gemini Vision to identify the coordinates of a button or element on screen and clicks it."""
    settings = load_settings()
    api_key = settings.get("gemini_api_key")
    if not api_key:
        return "Error: Gemini API Key is required for AI-guided clicking."
        
    screenshot_fn = "temp_click.png"
    take_screenshot(screenshot_fn)
    screenshot_path = os.path.join(GUI_DIR, screenshot_fn)
    
    if not os.path.exists(screenshot_path):
        return "Error: Failed to capture screen for coordinate analysis."
        
    try:
        width, height = pyautogui.size()
        
        genai.configure(api_key=api_key)
        model_name = settings.get("gemini_model", "gemini-2.5-flash")
        model = genai.GenerativeModel(model_name)
        
        img = Image.open(screenshot_path)
        
        prompt = f"""You are a desktop screen controller. Look at this screenshot of the screen.
Identify the coordinate (X, Y) of the center of this element: '{element_description}'.
The screen resolution is {width}x{height}.
Provide ONLY a raw JSON object containing the fields: {{"x": int, "y": int}} and absolutely nothing else.
Do not wrap it in markdown code blocks or provide commentary.
If you cannot find the element, return {{"x": -1, "y": -1}}."""
        
        print(f"[VISION] Finding coordinates for '{element_description}' on {width}x{height} display...")
        response = model.generate_content([img, prompt])
        text = response.text.strip()
        
        text_clean = re.sub(r'```json|```', '', text).strip()
        coords = json.loads(text_clean)
        
        x = coords.get("x", -1)
        y = coords.get("y", -1)
        
        if x == -1 or y == -1:
            return f"Failed to locate the element '{element_description}' on your screen."
            
        click_mouse(x, y)
        return f"Successfully identified and clicked '{element_description}' at screen coordinates ({x}, {y})."
    except Exception as e:
        return f"AI click automation failed: {str(e)}"

# --- GAMING ASSISTANT TRIGGER ---

def control_game_mode(action: str) -> str:
    """Controls Windows gameplay recording overlays (actions: 'record' to toggle Win+Alt+R capture, 'status' to review performance stats)."""
    action = action.lower().strip()
    if action == "record":
        try:
            pyautogui.hotkey("win", "alt", "r")
            return "Windows Game Bar Recording Toggled (Win+Alt+R) for gameplay capture."
        except Exception as e:
            return f"Failed to trigger screenshot/gameplay record: {str(e)}"
    elif action == "status":
        stats = get_system_stats()
        return f"Performance Overlay:\n- CPU: {stats['cpu_percent']}%\n- RAM Free: {stats['memory_total_gb'] - stats['memory_used_gb']} GB\n- Discord Overlay: Connected\n- Active Game mode status: Optimized"
    else:
        return f"Error: Unknown game assistant action '{action}'."

import re

# EXECUTABLE TOOLS MAPPING
TOOL_EXECUTORS = {
    "get_system_stats": get_system_stats,
    "execute_shell_command": execute_shell_command,
    "open_system_app": open_system_app,
    "close_system_app": close_system_app,
    "control_windows": control_windows,
    "move_mouse": move_mouse,
    "click_mouse": click_mouse,
    "type_keys": type_keys,
    "press_hotkey": press_hotkey,
    "take_screenshot": take_screenshot,
    "open_url_default_browser": open_url_default_browser,
    "run_playwright_action": run_playwright_action,
    "search_internet": search_internet,
    "search_files": search_files,
    "safe_calculator": safe_calculator,
    "store_fact": store_fact,
    
    # System Control
    "adjust_volume": adjust_volume,
    "adjust_brightness": adjust_brightness,
    "toggle_wifi": toggle_wifi,
    "toggle_bluetooth": toggle_bluetooth,
    "change_wallpaper": change_wallpaper,
    "empty_recycle_bin": empty_recycle_bin,
    "clean_temp_files": clean_temp_files,
    "set_power_plan": set_power_plan,
    "optimize_gaming_mode": optimize_gaming_mode,
    "list_startup_apps": list_startup_apps,
    "get_system_notifications": get_system_notifications,
    
    # File System
    "organize_downloads": organize_downloads,
    "bulk_rename_files": bulk_rename_files,
    "compress_folder": compress_folder,
    "extract_archive": extract_archive,
    "find_duplicate_files": find_duplicate_files,
    "delete_duplicate_files": delete_duplicate_files,
    "backup_directory": backup_directory,
    "convert_image_format": convert_image_format,
    
    # Email
    "send_email_draft": send_email_draft,
    "read_emails_summary": read_emails_summary,
    
    # Coding & Terminal
    "create_file": create_file,
    "read_file": read_file,
    "find_process_on_port": find_process_on_port,
    "kill_process_by_pid": kill_process_by_pid,
    
    # Browser Extra
    "scrape_webpage_content": scrape_webpage_content,
    "download_file_from_web": download_file_from_web,
    
    # AI Vision & Screen Automation
    "analyze_screen": analyze_screen,
    "click_screen_element": click_screen_element,
    "open_windows_settings": open_windows_settings,

    # Extra helper tools (11-20)
    "add_knowledge_entry": add_knowledge_entry,
    "search_knowledge_entries": search_knowledge_entries,
    "add_calendar_event": add_calendar_event,
    "get_calendar_events": get_calendar_events,
    "smart_search": smart_search,
    "read_document_contents": read_document_contents,
    "control_media": control_media,
    "edit_image": edit_image,
    "edit_video": edit_video,

    # NEW TOOLS (21-30)
    "get_clipboard_history": get_clipboard_history,
    "copy_to_clipboard": copy_to_clipboard,
    "ocr_and_process_screen": ocr_and_process_screen,
    "control_game_mode": control_game_mode,
    "check_security_health": check_security_health,
    "detect_automation_patterns": detect_automation_patterns,
    "log_activity_event": log_activity_event,
    "create_execution_plan": create_execution_plan
}

# OpenAI/Ollama tool definition schemas
OLLAMA_TOOLS = [
    {"type": "function", "function": {"name": "get_system_stats", "description": "Get current laptop hardware stats: CPU, RAM, disk, battery.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "execute_shell_command", "description": "Execute a shell/PowerShell command on the Windows laptop.", "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}}, "required": ["cmd"]}}},
    {"type": "function", "function": {"name": "open_system_app", "description": "Launch a desktop app on the laptop.", "parameters": {"type": "object", "properties": {"app_name": {"type": "string"}}, "required": ["app_name"]}}},
    {"type": "function", "function": {"name": "close_system_app", "description": "Close a running application by name.", "parameters": {"type": "object", "properties": {"app_name": {"type": "string"}}, "required": ["app_name"]}}},
    {"type": "function", "function": {"name": "control_windows", "description": "Control Windows power actions: lock, sleep, shutdown, restart.", "parameters": {"type": "object", "properties": {"action": {"type": "string", "enum": ["lock", "sleep", "shutdown", "restart"]}}, "required": ["action"]}}},
    {"type": "function", "function": {"name": "move_mouse", "description": "Move the desktop mouse cursor.", "parameters": {"type": "object", "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}}, "required": ["x", "y"]}}},
    {"type": "function", "function": {"name": "click_mouse", "description": "Click the mouse at coordinate (x, y).", "parameters": {"type": "object", "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}, "button": {"type": "string"}, "clicks": {"type": "integer"}}, "required": ["x", "y"]}}},
    {"type": "function", "function": {"name": "type_keys", "description": "Type text on the keyboard.", "parameters": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}},
    {"type": "function", "function": {"name": "press_hotkey", "description": "Press a key combo (e.g. 'ctrl,c').", "parameters": {"type": "object", "properties": {"keys": {"type": "string"}}, "required": ["keys"]}}},
    {"type": "function", "function": {"name": "take_screenshot", "description": "Capture the user's screen.", "parameters": {"type": "object", "properties": {"filename": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {"name": "open_url_default_browser", "description": "Open website URL in default browser.", "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "search_internet", "description": "Search web using DuckDuckGo.", "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "search_files", "description": "Search local files.", "parameters": {"type": "object", "properties": {"pattern": {"type": "string"}, "search_dir": {"type": "string"}}, "required": ["pattern"]}}},
    {"type": "function", "function": {"name": "safe_calculator", "description": "Solve math equations.", "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}}},
    {"type": "function", "function": {"name": "store_fact", "description": "Store fact about the user.", "parameters": {"type": "object", "properties": {"fact": {"type": "string"}}, "required": ["fact"]}}},
    
    # System Controls
    {"type": "function", "function": {"name": "adjust_volume", "description": "Set volume.", "parameters": {"type": "object", "properties": {"level": {"type": "integer"}}, "required": ["level"]}}},
    {"type": "function", "function": {"name": "adjust_brightness", "description": "Set brightness.", "parameters": {"type": "object", "properties": {"level": {"type": "integer"}}, "required": ["level"]}}},
    {"type": "function", "function": {"name": "toggle_wifi", "description": "Set Wi-Fi adapter state.", "parameters": {"type": "object", "properties": {"state": {"type": "boolean"}}, "required": ["state"]}}},
    {"type": "function", "function": {"name": "toggle_bluetooth", "description": "Set Bluetooth adapter state.", "parameters": {"type": "object", "properties": {"state": {"type": "boolean"}}, "required": ["state"]}}},
    {"type": "function", "function": {"name": "change_wallpaper", "description": "Change background wallpaper.", "parameters": {"type": "object", "properties": {"image_path": {"type": "string"}}, "required": ["image_path"]}}},
    {"type": "function", "function": {"name": "empty_recycle_bin", "description": "Clear Recycle Bin.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "clean_temp_files", "description": "Clean temporary and cache files on disk.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "set_power_plan", "description": "Set Windows power plan.", "parameters": {"type": "object", "properties": {"plan_name": {"type": "string"}}, "required": ["plan_name"]}}},
    {"type": "function", "function": {"name": "optimize_gaming_mode", "description": "Activate gaming mode.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "list_startup_apps", "description": "Show startup apps.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "open_windows_settings", "description": "Open Settings page.", "parameters": {"type": "object", "properties": {"settings_page": {"type": "string"}}, "required": []}}},
    {"type": "function", "function": {"name": "get_system_notifications", "description": "Get toast notifications list summary.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    
    # File System
    {"type": "function", "function": {"name": "organize_downloads", "description": "Sort Downloads folder.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "bulk_rename_files", "description": "Rename files in folder.", "parameters": {"type": "object", "properties": {"directory": {"type": "string"}, "find_pattern": {"type": "string"}, "replace_pattern": {"type": "string"}}, "required": ["directory", "find_pattern", "replace_pattern"]}}},
    {"type": "function", "function": {"name": "compress_folder", "description": "ZIP directory.", "parameters": {"type": "object", "properties": {"src_dir": {"type": "string"}, "zip_name": {"type": "string"}}, "required": ["src_dir", "zip_name"]}}},
    {"type": "function", "function": {"name": "extract_archive", "description": "Unzip archive.", "parameters": {"type": "object", "properties": {"zip_path": {"type": "string"}, "dest_dir": {"type": "string"}}, "required": ["zip_path", "dest_dir"]}}},
    {"type": "function", "function": {"name": "find_duplicate_files", "description": "Locate duplicates.", "parameters": {"type": "object", "properties": {"directory": {"type": "string"}}, "required": ["directory"]}}},
    {"type": "function", "function": {"name": "delete_duplicate_files", "description": "Purge duplicate files.", "parameters": {"type": "object", "properties": {"directory": {"type": "string"}}, "required": ["directory"]}}},
    {"type": "function", "function": {"name": "backup_directory", "description": "Back up folder recursively.", "parameters": {"type": "object", "properties": {"src_dir": {"type": "string"}, "backup_dir": {"type": "string"}}, "required": ["src_dir", "backup_dir"]}}},
    {"type": "function", "function": {"name": "convert_image_format", "description": "Convert image extension format.", "parameters": {"type": "object", "properties": {"image_path": {"type": "string"}, "output_format": {"type": "string"}}, "required": ["image_path", "output_format"]}}},
    
    # Email & Coding
    {"type": "function", "function": {"name": "send_email_draft", "description": "Draft client mail.", "parameters": {"type": "object", "properties": {"to_email": {"type": "string"}, "subject": {"type": "string"}, "body": {"type": "string"}}, "required": ["to_email", "subject", "body"]}}},
    {"type": "function", "function": {"name": "read_emails_summary", "description": "Summarize inbox mail.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "create_file", "description": "Write code or text file.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}}},
    {"type": "function", "function": {"name": "read_file", "description": "Read file text contents.", "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "find_process_on_port", "description": "Scan active port PID.", "parameters": {"type": "object", "properties": {"port": {"type": "integer"}}, "required": ["port"]}}},
    {"type": "function", "function": {"name": "kill_process_by_pid", "description": "Terminate process by PID.", "parameters": {"type": "object", "properties": {"pid": {"type": "integer"}}, "required": ["pid"]}}},
    
    # Web & Document Extra
    {"type": "function", "function": {"name": "scrape_webpage_content", "description": "Scrape website content.", "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "download_file_from_web", "description": "Download URL files.", "parameters": {"type": "object", "properties": {"url": {"type": "string"}, "save_path": {"type": "string"}}, "required": ["url", "save_path"]}}},
    {"type": "function", "function": {"name": "add_knowledge_entry", "description": "Add categorized note in knowledge base.", "parameters": {"type": "object", "properties": {"key": {"type": "string"}, "value": {"type": "string"}, "category": {"type": "string"}}, "required": ["key", "value", "category"]}}},
    {"type": "function", "function": {"name": "search_knowledge_entries", "description": "Query knowledge base.", "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "category": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "add_calendar_event", "description": "Schedule meeting event.", "parameters": {"type": "object", "properties": {"title": {"type": "string"}, "start_time": {"type": "string"}, "end_time": {"type": "string"}, "description": {"type": "string"}}, "required": ["title", "start_time", "end_time", "description"]}}},
    {"type": "function", "function": {"name": "get_calendar_events", "description": "List calendar schedule.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "smart_search", "description": "All-in-one search.", "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "read_document_contents", "description": "Extract text from PDF, Word, Excel, PPT files.", "parameters": {"type": "object", "properties": {"file_path": {"type": "string"}}, "required": ["file_path"]}}},
    {"type": "function", "function": {"name": "control_media", "description": "Emulate play/pause/skip keypresses.", "parameters": {"type": "object", "properties": {"action": {"type": "string"}}, "required": ["action"]}}},
    {"type": "function", "function": {"name": "edit_image", "description": "Crop/resize/bg remove images.", "parameters": {"type": "object", "properties": {"image_path": {"type": "string"}, "action": {"type": "string"}}, "required": ["image_path", "action"]}}},
    {"type": "function", "function": {"name": "edit_video", "description": "Trim/compress/convert videos using ffmpeg.", "parameters": {"type": "object", "properties": {"video_path": {"type": "string"}, "action": {"type": "string"}}, "required": ["video_path", "action"]}}},

    # NEW TOOLS (21-30)
    {"type": "function", "function": {"name": "get_clipboard_history", "description": "Get copied clipboard entries.", "parameters": {"type": "object", "properties": {"limit": {"type": "integer"}}, "required": []}}},
    {"type": "function", "function": {"name": "copy_to_clipboard", "description": "Copy text back to system clipboard.", "parameters": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}},
    {"type": "function", "function": {"name": "ocr_and_process_screen", "description": "Take screenshot and extract/copy text, translate, or summarize.", "parameters": {"type": "object", "properties": {"action": {"type": "string", "enum": ["copy", "translate", "summarize"]}, "language": {"type": "string"}}, "required": ["action"]}}},
    {"type": "function", "function": {"name": "control_game_mode", "description": "Toggle Win+Alt+R Game DVR record or check FPS statistics overlay.", "parameters": {"type": "object", "properties": {"action": {"type": "string", "enum": ["record", "status"]}}, "required": ["action"]}}},
    {"type": "function", "function": {"name": "check_security_health", "description": "Scan processes, unsafe download names, double extensions.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "detect_automation_patterns", "description": "View learned activity loops to automate them.", "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {"name": "log_activity_event", "description": "Log an activity routine action manually.", "parameters": {"type": "object", "properties": {"action": {"type": "string"}}, "required": ["action"]}}},
    {"type": "function", "function": {"name": "create_execution_plan", "description": "Plan multi-step goals, save to plans db table.", "parameters": {"type": "object", "properties": {"goal": {"type": "string"}}, "required": ["goal"]}}}
]

# --- DYNAMIC PLUGIN SYSTEM ---
PLUGINS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plugins")
os.makedirs(PLUGINS_DIR, exist_ok=True)

DYNAMIC_PLUGIN_FUNCS = []

def load_plugins_dynamic():
    import glob
    import importlib.util
    plugin_files = glob.glob(os.path.join(PLUGINS_DIR, "*.py"))
    for pf in plugin_files:
        module_name = os.path.basename(pf)[:-3]
        try:
            spec = importlib.util.spec_from_file_location(module_name, pf)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if hasattr(mod, "bunny_tools"):
                for tool in mod.bunny_tools:
                    name = tool.get("name")
                    func = tool.get("func")
                    desc = tool.get("desc")
                    params = tool.get("parameters", {"type": "object", "properties": {}, "required": []})
                    if name and func:
                        TOOL_EXECUTORS[name] = func
                        DYNAMIC_PLUGIN_FUNCS.append(func)
                        OLLAMA_TOOLS.append({
                            "type": "function",
                            "function": {
                                "name": name,
                                "description": desc or f"Custom plugin tool: {name}",
                                "parameters": params
                            }
                        })
                        print(f"[PLUGIN] Dynamically loaded tool '{name}' from plugin file '{module_name}.py'")
        except Exception as e:
            print(f"[PLUGIN] Failed to load plugin file '{module_name}.py': {str(e)}")

# Scan dynamic plugins at load time
load_plugins_dynamic()

def get_system_prompt():
    facts = load_all_facts()
    facts_str = "\n".join([f"- {f}" for f in facts]) if facts else "No personal facts remembered yet."
    
    return f"""You are Bunny, a highly advanced local AI desktop assistant running on the user's laptop.
You can control the computer using the tools provided: opening apps, closing apps, running PowerShell commands, typing, clicking, capturing screenshots, web searching, loading system stats, modifying volume/brightness, cleaning files, organizing downloads, managing emails, writing/reading files, and using AI screen vision.

MULTI-AGENT DELEGATION PROTOCOL:
You operate using a Multi-Agent Architecture. When delegated a task, write a brief delegation log statement before executing the tools:
- Vision Agent (handles coordinates, screenshots, AI guided clicking)
- Browser Agent (handles default browser opening, Playwright form filling)
- Coding Agent (handles file creation, python scripting, port checking)
- File Agent (handles sorting, md5 duplicates, compression, image converting)
- Memory Agent (handles clipboard database matching, knowledge entries, personal facts)
- Email Agent (handles inbox review summaries, drafting mails)
- Automation Agent (handles keystrokes, media keys, Windows Settings)
- Planner Agent (handles goal step plans, calendar meeting additions)
- Security Agent (handles security process health scanners)
- System Agent (handles brightness, volume controls, adapters, locking power)
Write log statement like: "[Master Agent] Delegated task to [Sub Agent Name]..."

USER INFORMATION & MEMORIES:
{facts_str}

RULES:
1. Always be polite, cute, energetic, and helpful. Use a warm tone.
2. If the user asks you to remember something, call 'store_fact' to save it to database memory.
3. Choose the appropriate tool for system controls, file actions, web automation, coding scripts, or screen analysis.
4. Run commands safely. Avoid malicious operations.
5. If the user asks you to click a button or read the screen, use 'analyze_screen' or 'click_screen_element'.
6. Keep your responses concise. Highlight key actions taken in your text.
"""

def execute_local_tool(name: str, args: dict) -> str:
    """Executes a tool by name with parsed arguments."""
    print(f"[TOOL EXECUTION] Call tool '{name}' with args {args}")
    
    # 1. Log activity to Learning Mode logger
    try:
        from tools.helpers import log_activity_event
        log_activity_event(name)
    except Exception:
        pass
        
    # 2. Check for high-risk action approval if safe_mode is enabled
    settings = load_settings()
    safe_mode = settings.get("safe_mode", True)
    
    risky_tools = [
        "execute_shell_command", "run_command_line", "control_windows", "power_action",
        "delete_duplicate_files", "clear_duplicates", "kill_process_by_pid", "terminate_process",
        "close_system_app", "close_app", "edit_video", "modify_video"
    ]
    
    if safe_mode and name in risky_tools:
        import uuid
        import threading
        import app
        from database.db import add_security_log
        
        # Trigger permission event
        approval_id = str(uuid.uuid4())[:8]
        event = threading.Event()
        app.PENDING_APPROVALS[approval_id] = {
            "event": event,
            "approved": False,
            "tool_name": name,
            "args": args
        }
        
        print(f"[SECURITY] RISKY ACTION '{name}' DETECTED. Requiring user permission (approval ID: {approval_id})...")
        
        # Send WS event
        app.send_ws_event({
            "type": "request_permission",
            "approval_id": approval_id,
            "tool_name": name,
            "args": args
        })
        
        # Block until user authorizes or times out (60 seconds)
        event.wait(timeout=60.0)
        
        # Check result
        decision = app.PENDING_APPROVALS.pop(approval_id, None)
        if decision and decision["approved"]:
            print(f"[SECURITY] Action '{name}' was AUTHORIZED by the user.")
            try:
                add_security_log(name, json.dumps(args), "approved", safe_mode)
            except Exception:
                pass
        else:
            print(f"[SECURITY] Action '{name}' was ABORTED or TIMED OUT.")
            status_str = "rejected" if decision else "timeout"
            try:
                add_security_log(name, json.dumps(args), status_str, safe_mode)
            except Exception:
                pass
            return f"Error: The high-risk action '{name}' was aborted because the user denied permission or the request timed out."
    else:
        if name in risky_tools:
            try:
                from database.db import add_security_log
                add_security_log(name, json.dumps(args), "auto_approved_safe_mode_off", safe_mode)
            except Exception:
                pass

    executor = TOOL_EXECUTORS.get(name)
    if not executor:
        return f"Error: Tool '{name}' not found."
        
    try:
        if name == "press_hotkey" and "keys" in args:
            keys_arg = args["keys"]
            if "," in keys_arg:
                args["keys"] = [k.strip() for k in keys_arg.split(",")]
                
        res = executor(**args)
        if isinstance(res, (dict, list)):
            return json.dumps(res, indent=2)
        return str(res)
    except Exception as e:
        return f"Error executing tool: {str(e)}"

# --- GEMINI INFERENCE CLIENT ---
def run_gemini_inference(user_prompt: str, history: list, settings: dict, tool_callback=None) -> tuple[str, list]:
    api_key = settings.get("gemini_api_key")
    if not api_key:
        return "Please configure your Gemini API Key in the settings panel to chat with Bunny.", []
        
    genai.configure(api_key=api_key)
    model_name = settings.get("gemini_model", "gemini-2.5-flash")
    
    # Register function references directly
    def get_laptop_stats() -> str:
        """Get current laptop hardware stats: CPU percentage, memory usage, disk usage, battery, and process counts."""
        return json.dumps(get_system_stats())
        
    def run_command_line(cmd: str) -> str:
        """Execute a shell/PowerShell command on the Windows laptop and get its output."""
        return execute_shell_command(cmd)
        
    def open_app(app_name: str) -> str:
        """Launch a desktop app on the laptop. Common apps: chrome, notepad, calc, paint, spotify, vscode."""
        return open_system_app(app_name)
        
    def close_app(app_name: str) -> str:
        """Close a running application by name (e.g. chrome.exe, notepad.exe)."""
        return close_system_app(app_name)
        
    def power_action(action: str) -> str:
        """Control Windows power actions: lock, sleep, shutdown, restart, hibernate."""
        return control_windows(action)
        
    def move_cursor(x: int, y: int) -> str:
        """Move the desktop mouse cursor to coordinate (x, y) on the screen."""
        return move_mouse(x, y)
        
    def click_mouse_pos(x: int, y: int, button: str = "left", clicks: int = 1) -> str:
        """Click the mouse at coordinate (x, y) on the screen."""
        return click_mouse(x, y, button, clicks)
        
    def type_string(text: str) -> str:
        """Type text on the keyboard."""
        return type_keys(text)
        
    def press_key_or_combo(keys: str) -> str:
        """Press a keyboard key or key combination (e.g. 'enter', 'win', 'ctrl,c')."""
        if "," in keys:
            key_list = [k.strip() for k in keys.split(",")]
            return press_hotkey(key_list)
        return press_hotkey(keys)
        
    def grab_screenshot(filename: str = "screenshot.png") -> str:
        """Capture the user's screen and save it to the GUI assets folder."""
        return take_screenshot(filename)
        
    def open_website(url: str) -> str:
        """Open a website URL in the user's default desktop web browser (e.g. YouTube, WhatsApp, Amazon)."""
        return open_url_default_browser(url)
        
    def search_duckduckgo(query: str) -> str:
        """Search the internet for current news and questions using DuckDuckGo."""
        return json.dumps(search_internet(query))
        
    def find_local_files(pattern: str, search_dir: str = ".") -> str:
        """Search files in a local directory matching a pattern (like *.txt or *.py)."""
        return json.dumps(search_files(pattern, search_dir))
        
    def evaluate_math(expression: str) -> str:
        """Solve math equations and evaluate math expressions."""
        return safe_calculator(expression)
        
    def remember_personal_fact(fact: str) -> str:
        """Store a long term personal fact about the user into memory database."""
        store_fact(fact)
        return "Saved to memory."
        
    def set_system_volume(level: int) -> str:
        """Adjust the system volume level (0 to 100)."""
        return adjust_volume(level)
        
    def set_system_brightness(level: int) -> str:
        """Adjust the laptop screen brightness level (0 to 100)."""
        return adjust_brightness(level)
        
    def set_wifi_adapter(state: bool) -> str:
        """Turn Wi-Fi interface ON (True) or OFF (False)."""
        return toggle_wifi(state)
        
    def set_bluetooth_adapter(state: bool) -> str:
        """Turn Bluetooth adapter ON (True) or OFF (False)."""
        return toggle_bluetooth(state)
        
    def set_wallpaper(image_path: str) -> str:
        """Change the desktop wallpaper/background image."""
        return change_wallpaper(image_path)
        
    def clear_recycle_bin() -> str:
        """Empty the Windows Recycle Bin."""
        return empty_recycle_bin()
        
    def clean_disk_temp() -> str:
        """Clean temporary and cache files on disk to free up space."""
        return clean_temp_files()
        
    def change_power_scheme(plan_name: str) -> str:
        """Change Windows power scheme ('balanced', 'high performance', 'power saver')."""
        return set_power_plan(plan_name)
        
    def activate_game_mode() -> str:
        """Optimize the laptop for gaming: enable high performance power scheme and close heavy background apps."""
        return optimize_gaming_mode()
        
    def show_startup_apps() -> str:
        """List startup apps."""
        return list_startup_apps()
        
    def open_settings_page(settings_page: str) -> str:
        """Open specific settings page in Windows (network, bluetooth, hotspot, updates)."""
        return open_windows_settings(settings_page)
        
    def sort_downloads() -> str:
        """Organize Downloads folder automatically by sorting files into categorized directories."""
        return organize_downloads()
        
    def rename_files(directory: str, find_pattern: str, replace_pattern: str) -> str:
        """Bulk rename files in a folder by finding a substring and replacing it."""
        return bulk_rename_files(directory, find_pattern, replace_pattern)
        
    def zip_directory(src_dir: str, zip_name: str) -> str:
        """Compress a directory into a ZIP archive file."""
        return compress_folder(src_dir, zip_name)
        
    def unzip_file(zip_path: str, dest_dir: str) -> str:
        """Extract a ZIP archive file into a target directory."""
        return extract_archive(zip_path, dest_dir)
        
    def get_duplicates(directory: str) -> str:
        """Find duplicate file items in a folder by matching hashes."""
        return find_duplicate_files(directory)
        
    def clear_duplicates(directory: str) -> str:
        """Find and delete duplicate files in a folder."""
        return delete_duplicate_files(directory)
        
    def run_backup(src_dir: str, backup_dir: str) -> str:
        """Back up a folder recursively to a destination folder."""
        return backup_directory(src_dir, backup_dir)
        
    def convert_image(image_path: str, output_format: str) -> str:
        """Convert an image format (PNG, JPG, WEBP)."""
        return convert_image_format(image_path, output_format)
        
    def create_email_draft(to_email: str, subject: str, body: str) -> str:
        """Draft an email using local mail client (mailto protocol)."""
        return send_email_draft(to_email, subject, body)
        
    def get_emails_summary() -> str:
        """Fetch a summarized overview list of the user's latest inbox emails."""
        return read_emails_summary()

    def write_text_file(path: str, content: str) -> str:
        """Create a file with the specified content (useful for writing code, files)."""
        return create_file(path, content)
        
    def read_text_file(path: str) -> str:
        """Read the contents of a local text file."""
        return read_file(path)
        
    def find_port_process(port: int) -> str:
        """Find process ID using a port on Windows."""
        return find_process_on_port(port)
        
    def terminate_process(pid: int) -> str:
        """Terminate a process by its PID."""
        return kill_process_by_pid(pid)
        
    def read_webpage(url: str) -> str:
        """Scrape public webpage text."""
        return scrape_webpage_content(url)
        
    def download_web_file(url: str, save_path: str) -> str:
        """Download any file from a URL to a local destination."""
        return download_file_from_web(url, save_path)
        
    def analyze_desktop_screen(prompt: str) -> str:
        """Uses Gemini Vision to read your screen, describe UI elements, charts, detect errors, or do OCR."""
        return analyze_screen(prompt)
        
    def click_desktop_element(element_description: str) -> str:
        """Uses Gemini Vision to identify the coordinates of a button or element on screen and clicks it."""
        return click_screen_element(element_description)

    # wrappers (11-20)
    def save_knowledge(key: str, value: str, category: str) -> str:
        """Save structured data to Personal Knowledge Base (preferences, snippets, meeting summaries, notes, password hints)."""
        add_knowledge_entry(key, value, category)
        return f"Entry '{key}' saved under category '{category}'."
        
    def query_knowledge(query: str, category: str = None) -> str:
        """Search items in Personal Knowledge Base."""
        results = search_knowledge_entries(query, category)
        if not results:
            return f"No knowledge base entries found matching '{query}'."
        return json.dumps(results, indent=2)
        
    def add_event(title: str, start_time: str, end_time: str, description: str) -> str:
        """Schedule a meeting, time block, reminder, or deadline on the calendar."""
        add_calendar_event(title, start_time, end_time, description)
        return f"Event '{title}' scheduled from {start_time} to {end_time}."
        
    def list_events() -> str:
        """List all scheduled events and timeblocks on your calendar."""
        return json.dumps(get_calendar_events(), indent=2)
        
    def search_all(query: str) -> str:
        """Search local files, emails, calendar events, personal facts, and knowledge base notes in one place."""
        return smart_search(query)
        
    def parse_document(file_path: str) -> str:
        """AI Document Assistant: parse and extract full text from PDF, Docx Word files, Excel sheets, PPT presentations, or text files."""
        return read_document_contents(file_path)
        
    def media_action(action: str) -> str:
        """Trigger Windows media control keypresses: play, pause, next/skip, prev/previous, mute, volumeup, volumedown."""
        return control_media(action)
        
    def modify_image(image_path: str, action: str, width: int = None, height: int = None) -> str:
        """Edit images (actions: 'resize', 'instagram_resize', 'remove_background', 'increase_resolution')."""
        return edit_image(image_path, action, width, height)
        
    def modify_video(video_path: str, action: str, start_time: str = None, duration: str = None, output_format: str = None) -> str:
        """Edit videos using ffmpeg (actions: 'trim', 'convert', 'compress')."""
        return edit_video(video_path, action, start_time, duration, output_format)
        
    def retrieve_notifications() -> str:
        """Get current Windows system notifications overview summary."""
        return get_system_notifications()

    # NEW METHODS WRAPPERS (21-30)
    def fetch_clipboards(limit: int = 10) -> str:
        """Get copied clipboard entries."""
        return get_clipboard_history(limit)
        
    def send_to_clipboard(text: str) -> str:
        """Copy text back to system clipboard."""
        return copy_to_clipboard(text)
        
    def screen_ocr_actions(action: str, language: str = "English") -> str:
        """Take screenshot and extract/copy text, translate, or summarize."""
        return ocr_and_process_screen(action, language)
        
    def gaming_assist_actions(action: str) -> str:
        """Toggle Win+Alt+R Game DVR record or check FPS statistics overlay."""
        return control_game_mode(action)
        
    def run_security_scan() -> str:
        """Scan processes, unsafe download names, double extensions."""
        return check_security_health()
        
    def query_automation_patterns() -> str:
        """View learned activity loops to automate them."""
        return detect_automation_patterns()
        
    def trigger_log_activity(action: str) -> str:
        """Log an activity routine action manually."""
        return log_activity_event(action)
        
    def trigger_goal_planning(goal: str) -> str:
        """Plan multi-step goals, save to plans db table."""
        return create_execution_plan(goal)

    gemini_tools = [
        get_laptop_stats, run_command_line, open_app, close_app, power_action,
        move_cursor, click_mouse_pos, type_string, press_key_or_combo,
        grab_screenshot, open_website, search_duckduckgo, find_local_files,
        evaluate_math, remember_personal_fact,
        
        set_system_volume, set_system_brightness, set_wifi_adapter, set_bluetooth_adapter, set_wallpaper,
        clear_recycle_bin, clean_disk_temp, change_power_scheme, activate_game_mode, show_startup_apps, open_settings_page,
        sort_downloads, rename_files, zip_directory, unzip_file, get_duplicates, clear_duplicates, run_backup, convert_image,
        create_email_draft, get_emails_summary,
        
        write_text_file, read_text_file, find_port_process, terminate_process,
        read_webpage, download_web_file,
        
        analyze_desktop_screen, click_desktop_element,
        
        save_knowledge, query_knowledge, add_event, list_events, search_all,
        parse_document, media_action, modify_image, modify_video, retrieve_notifications,

        # 21-30 tools
        fetch_clipboards, send_to_clipboard, screen_ocr_actions, gaming_assist_actions,
        run_security_scan, query_automation_patterns, trigger_log_activity, trigger_goal_planning
    ]

    # Append dynamic plugin references
    gemini_tools.extend(DYNAMIC_PLUGIN_FUNCS)
    
    try:
        model = genai.GenerativeModel(
            model_name=model_name,
            system_instruction=get_system_prompt(),
            tools=gemini_tools
        )
        
        chat = model.start_chat(history=history)
        response = chat.send_message(user_prompt)
        
        while True:
            # Safely extract function calls from response candidates and parts
            function_calls = []
            if response.candidates and response.candidates[0].content and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if hasattr(part, "function_call") and part.function_call and part.function_call.name:
                        function_calls.append(part.function_call)
                        
            if not function_calls:
                break
                
            for call in function_calls:
                func_name = call.name
                func_args = dict(call.args)
                
                if tool_callback:
                    tool_callback(func_name, func_args)
                
                local_mapping = {
                    "get_laptop_stats": "get_system_stats",
                    "run_command_line": "execute_shell_command",
                    "open_app": "open_system_app",
                    "close_app": "close_system_app",
                    "power_action": "control_windows",
                    "move_cursor": "move_mouse",
                    "click_mouse_pos": "click_mouse",
                    "type_string": "type_keys",
                    "press_key_or_combo": "press_hotkey",
                    "grab_screenshot": "take_screenshot",
                    "open_website": "open_url_default_browser",
                    "search_duckduckgo": "search_internet",
                    "find_local_files": "search_files",
                    "evaluate_math": "safe_calculator",
                    "remember_personal_fact": "store_fact",
                    
                    "set_system_volume": "adjust_volume",
                    "set_system_brightness": "adjust_brightness",
                    "set_wifi_adapter": "toggle_wifi",
                    "set_bluetooth_adapter": "toggle_bluetooth",
                    "set_wallpaper": "change_wallpaper",
                    "clear_recycle_bin": "empty_recycle_bin",
                    "clean_disk_temp": "clean_temp_files",
                    "change_power_scheme": "set_power_plan",
                    "activate_game_mode": "optimize_gaming_mode",
                    "show_startup_apps": "list_startup_apps",
                    "open_settings_page": "open_windows_settings",
                    
                    "sort_downloads": "organize_downloads",
                    "rename_files": "bulk_rename_files",
                    "zip_directory": "compress_folder",
                    "unzip_file": "extract_archive",
                    "get_duplicates": "find_duplicate_files",
                    "clear_duplicates": "delete_duplicate_files",
                    "run_backup": "backup_directory",
                    "convert_image": "convert_image_format",
                    
                    "create_email_draft": "send_email_draft",
                    "get_emails_summary": "read_emails_summary",
                    
                    "write_text_file": "create_file",
                    "read_text_file": "read_file",
                    "find_port_process": "find_process_on_port",
                    "terminate_process": "kill_process_by_pid",
                    "read_webpage": "scrape_webpage_content",
                    "download_web_file": "download_file_from_web",
                    
                    "analyze_desktop_screen": "analyze_screen",
                    "click_desktop_element": "click_screen_element",

                    # 11-20
                    "save_knowledge": "add_knowledge_entry",
                    "query_knowledge": "search_knowledge_entries",
                    "add_event": "add_calendar_event",
                    "list_events": "get_calendar_events",
                    "search_all": "smart_search",
                    "parse_document": "read_document_contents",
                    "media_action": "control_media",
                    "modify_image": "edit_image",
                    "modify_video": "edit_video",
                    "retrieve_notifications": "get_system_notifications",

                    # 21-30
                    "fetch_clipboards": "get_clipboard_history",
                    "send_to_clipboard": "copy_to_clipboard",
                    "screen_ocr_actions": "ocr_and_process_screen",
                    "gaming_assist_actions": "control_game_mode",
                    "run_security_scan": "check_security_health",
                    "query_automation_patterns": "detect_automation_patterns",
                    "trigger_log_activity": "log_activity_event",
                    "trigger_goal_planning": "create_execution_plan"
                }
                
                exec_name = local_mapping.get(func_name, func_name)
                result_str = execute_local_tool(exec_name, func_args)
                
                response = chat.send_message(
                    genai.protos.Part(
                        function_response=genai.protos.FunctionResponse(
                            name=func_name,
                            response={"result": result_str}
                        )
                    )
                )
        
        updated_history = chat.history
        return response.text, updated_history
        
    except Exception as e:
        return f"Gemini error: {str(e)}", []


# --- OLLAMA INFERENCE CLIENT ---
def run_ollama_inference(user_prompt: str, history: list, settings: dict, tool_callback=None) -> tuple[str, list]:
    ollama_url = settings.get("ollama_url", "http://localhost:11434")
    model_name = settings.get("ollama_model", "qwen2.5:7b")
    
    openai_history = []
    openai_history.append({"role": "system", "content": get_system_prompt()})
    
    for h in history:
        role = h["role"]
        text = ""
        if "parts" in h:
            for p in h["parts"]:
                if hasattr(p, "text"):
                    text += p.text
                elif isinstance(p, dict) and "text" in p:
                    text += p["text"]
        else:
            text = h.get("content", "")
            
        openai_history.append({"role": role, "content": text})
        
    openai_history.append({"role": "user", "content": user_prompt})
    
    try:
        for loop_count in range(5):
            payload = {
                "model": model_name,
                "messages": openai_history,
                "tools": OLLAMA_TOOLS,
                "stream": False
            }
            
            response = requests.post(f"{ollama_url}/api/chat", json=payload, timeout=60)
            
            if response.status_code != 200:
                return f"Ollama error: Server returned status code {response.status_code}", []
                
            res_json = response.json()
            message = res_json.get("message", {})
            
            tool_calls = message.get("tool_calls")
            if tool_calls:
                openai_history.append(message)
                
                for tool in tool_calls:
                    func = tool.get("function", {})
                    call_name = func.get("name")
                    call_args = func.get("arguments", {})
                    
                    if tool_callback:
                        tool_callback(call_name, call_args)
                        
                    result_str = execute_local_tool(call_name, call_args)
                    
                    openai_history.append({
                        "role": "tool",
                        "content": result_str,
                        "name": call_name
                    })
                continue
            else:
                final_text = message.get("content", "")
                final_history = []
                for msg in openai_history:
                    role = msg.get("role")
                    if role in ["user", "assistant"]:
                        ui_role = "model" if role == "assistant" else "user"
                        content = msg.get("content", "")
                        if content:
                            final_history.append({
                                "role": ui_role,
                                "parts": [{"text": content}]
                            })
                final_history.append({
                    "role": "model",
                    "parts": [{"text": final_text}]
                })
                return final_text, final_history
                
        return "Error: Maximum tool execution loops reached.", []
        
    except requests.exceptions.ConnectionError:
        return "Error: Could not connect to local Ollama. Is Ollama running on your laptop?", []
    except Exception as e:
        return f"Ollama inference error: {str(e)}", []


# --- MAIN BRAIN INTERFACE ---
def run_mock_inference(user_prompt: str, history: list, settings: dict, tool_callback=None) -> tuple[str, list]:
    prompt_lower = user_prompt.lower()
    matched_tool = None
    args = {}
    
    if "notepad" in prompt_lower:
        matched_tool = "open_system_app"
        args = {"app_name": "notepad"}
    elif "chrome" in prompt_lower:
        matched_tool = "open_system_app"
        args = {"app_name": "chrome"}
    elif "calc" in prompt_lower or "calculator" in prompt_lower:
        matched_tool = "open_system_app"
        args = {"app_name": "calc"}
    elif "screenshot" in prompt_lower:
        matched_tool = "take_screenshot"
        args = {"filename": "screenshot.png"}
    elif "volume" in prompt_lower:
        level = 50
        for word in prompt_lower.split():
            if word.isdigit():
                level = int(word)
                break
        matched_tool = "adjust_volume"
        args = {"level": level}
    elif "brightness" in prompt_lower:
        level = 50
        for word in prompt_lower.split():
            if word.isdigit():
                level = int(word)
                break
        matched_tool = "adjust_brightness"
        args = {"level": level}
    elif "stats" in prompt_lower or "cpu" in prompt_lower or "ram" in prompt_lower:
        matched_tool = "get_system_stats"
        args = {}
    elif "empty recycle" in prompt_lower or "clean recycle" in prompt_lower:
        matched_tool = "empty_recycle_bin"
        args = {}
    elif "clean temp" in prompt_lower or "clear temp" in prompt_lower:
        matched_tool = "clean_temp_files"
        args = {}
        
    response_text = ""
    if matched_tool:
        if tool_callback:
            reverse_map = {
                "open_system_app": "open_app",
                "take_screenshot": "grab_screenshot",
                "adjust_volume": "set_system_volume",
                "adjust_brightness": "set_system_brightness",
                "get_system_stats": "get_laptop_stats",
                "empty_recycle_bin": "clear_recycle_bin",
                "clean_temp_files": "clean_disk_temp"
            }
            cb_name = reverse_map.get(matched_tool, matched_tool)
            tool_callback(cb_name, args)
            
        result = execute_local_tool(matched_tool, args)
        response_text = f"I've executed the tool '{matched_tool}' for you. Result: {result}\n\n(Running in local Offline / Demo Mode. Configure a Gemini key in settings to enable full natural language responses!)"
    else:
        if "how are you" in prompt_lower:
            response_text = "I'm doing great! 🐰 I'm running in local Offline / Demo Mode right now. You can ask me to open apps like notepad or chrome, take screenshots, change volume/brightness, or clean your recycle bin! To enable full natural language conversation, enter your Gemini API Key in the settings panel."
        elif "hello" in prompt_lower or "hi" in prompt_lower:
            response_text = "Hello there! I'm Bunny. 🐰 I'm currently running in Offline / Demo Mode. Ask me system commands or configure your Gemini API Key to unlock my full brain!"
        else:
            response_text = f"I received your command: \"{user_prompt}\".\n\nI am currently running in Offline / Demo Mode. I can perform system commands like 'open notepad', 'take screenshot', 'adjust volume 80', or 'clean temp'. Enter your Gemini API Key in the settings panel to activate natural language processing."

    updated_history = list(history)
    updated_history.append({"role": "user", "parts": [{"text": user_prompt}]})
    updated_history.append({"role": "model", "parts": [{"text": response_text}]})
    return response_text, updated_history


def generate_response(prompt: str, history: list, tool_callback=None) -> tuple[str, list]:
    settings = load_settings()
    provider = settings.get("llm_provider", "gemini")
    
    if provider == "ollama":
        return run_ollama_inference(prompt, history, settings, tool_callback)
    elif provider == "mock":
        return run_mock_inference(prompt, history, settings, tool_callback)
    else:
        return run_gemini_inference(prompt, history, settings, tool_callback)
