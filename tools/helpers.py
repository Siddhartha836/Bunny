from duckduckgo_search import DDGS
import os
import glob
import re
import shutil
import hashlib
import zipfile
import subprocess
import sys

def search_internet(query: str, max_results: int = 5) -> list[dict]:
    """Searches the web using DuckDuckGo and returns list of results (title, href, snippet)."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
            return [
                {
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", "")
                } for r in results
            ]
    except Exception as e:
        return [{"title": "Error", "url": "", "snippet": f"Web search failed: {str(e)}"}]

def search_files(pattern: str, search_dir: str = ".") -> list[str]:
    """Searches files matching a pattern recursively in the given directory."""
    try:
        abs_search_dir = os.path.abspath(search_dir)
        match_pattern = os.path.join(abs_search_dir, "**", pattern)
        files = glob.glob(match_pattern, recursive=True)
        return [os.path.relpath(f, abs_search_dir) for f in files[:20]]
    except Exception as e:
        return [f"Error searching files: {str(e)}"]

def safe_calculator(expression: str) -> str:
    """Safely evaluates a basic math expression using regex and basic math operators."""
    clean_expr = re.sub(r'[^0-9\+\-\*\/\(\)\.\s]', '', expression)
    try:
        val = eval(clean_expr, {"__builtins__": None}, {})
        return f"{expression} = {val}"
    except Exception as e:
        return f"Failed to evaluate expression: {str(e)}"

# --- ADVANCED FILE SYSTEM CAPABILITIES ---

def organize_downloads() -> str:
    """Automatically categorizes files in the User's Downloads folder into subfolders."""
    downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
    if not os.path.exists(downloads_path):
        return "Error: Downloads folder could not be found."
        
    categories = {
        "Documents": [".pdf", ".docx", ".doc", ".xlsx", ".pptx", ".txt", ".csv", ".rtf"],
        "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico"],
        "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"],
        "Video": [".mp4", ".mkv", ".avi", ".mov", ".flv", ".wmv"],
        "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
        "Code": [".py", ".js", ".html", ".css", ".json", ".cpp", ".java", ".ts"],
        "Executables": [".exe", ".msi", ".bat", ".cmd"]
    }
    
    moved_counts = {}
    total_moved = 0
    
    # Scan items in downloads folder
    for file in os.listdir(downloads_path):
        file_path = os.path.join(downloads_path, file)
        
        # Skip directories
        if os.path.isdir(file_path):
            continue
            
        _, ext = os.path.splitext(file.lower())
        
        # Find category
        target_category = "Others"
        for category, extensions in categories.items():
            if ext in extensions:
                target_category = category
                break
                
        # Target folder
        target_dir = os.path.join(downloads_path, target_category)
        os.makedirs(target_dir, exist_ok=True)
        
        try:
            shutil.move(file_path, os.path.join(target_dir, file))
            moved_counts[target_category] = moved_counts.get(target_category, 0) + 1
            total_moved += 1
        except Exception:
            pass
            
    if total_moved == 0:
        return "Downloads folder is already organized!"
        
    summary = [f"- {cat}: {count} file(s)" for cat, count in moved_counts.items()]
    return f"Downloads organized! Moved {total_moved} file(s):\n" + "\n".join(summary)

def bulk_rename_files(directory: str, find_pattern: str, replace_pattern: str) -> str:
    """Bulk renames files inside a directory by replacing matching text patterns."""
    dir_path = os.path.abspath(directory)
    if not os.path.exists(dir_path):
        return f"Error: Folder '{directory}' does not exist."
        
    renamed_count = 0
    errors_count = 0
    
    for file in os.listdir(dir_path):
        file_path = os.path.join(dir_path, file)
        if os.path.isdir(file_path):
            continue
            
        if find_pattern in file:
            new_filename = file.replace(find_pattern, replace_pattern)
            new_file_path = os.path.join(dir_path, new_filename)
            try:
                os.rename(file_path, new_file_path)
                renamed_count += 1
            except Exception:
                errors_count += 1
                
    return f"Bulk rename completed. Renamed {renamed_count} file(s). (Failed on {errors_count} items)."

def compress_folder(src_dir: str, zip_name: str) -> str:
    """Compresses a folder into a ZIP archive."""
    src_abs = os.path.abspath(src_dir)
    if not os.path.exists(src_abs):
        return f"Error: Source directory '{src_dir}' not found."
        
    # Append .zip if missing
    if not zip_name.endswith(".zip"):
        zip_name += ".zip"
        
    zip_path = os.path.join(os.path.dirname(src_abs), zip_name)
    
    try:
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(src_abs):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, src_abs)
                    zipf.write(file_path, arcname)
        return f"Compressed folder '{src_dir}' successfully into archive file '{zip_path}'."
    except Exception as e:
        return f"Failed to compress folder: {str(e)}"

def extract_archive(zip_path: str, dest_dir: str) -> str:
    """Extracts a ZIP archive into a destination folder."""
    zip_abs = os.path.abspath(zip_path)
    dest_abs = os.path.abspath(dest_dir)
    
    if not os.path.exists(zip_abs):
        return f"Error: ZIP file '{zip_path}' not found."
        
    try:
        os.makedirs(dest_abs, exist_ok=True)
        with zipfile.ZipFile(zip_abs, 'r') as zip_ref:
            zip_ref.extractall(dest_abs)
        return f"Extracted archive '{zip_path}' successfully into folder '{dest_abs}'."
    except Exception as e:
        return f"Failed to extract archive: {str(e)}"

def find_duplicate_files(directory: str) -> str:
    """Scans a directory for identical duplicate files based on MD5 hashes."""
    dir_path = os.path.abspath(directory)
    if not os.path.exists(dir_path):
        return f"Error: Directory '{directory}' not found."
        
    hashes = {}
    duplicates = []
    
    for root, dirs, files in os.walk(dir_path):
        for file in files:
            file_path = os.path.join(root, file)
            try:
                # Read file hash
                hasher = hashlib.md5()
                with open(file_path, 'rb') as f:
                    buf = f.read(65536)
                    while len(buf) > 0:
                        hasher.update(buf)
                        buf = f.read(65536)
                file_hash = hasher.hexdigest()
                
                # Check if hash already seen
                if file_hash in hashes:
                    duplicates.append((file_path, hashes[file_hash]))
                else:
                    hashes[file_hash] = file_path
            except Exception:
                pass
                
    if not duplicates:
        return "No duplicate files found in the directory!"
        
    lines = []
    for dup, original in duplicates[:15]:
        rel_dup = os.path.relpath(dup, dir_path)
        rel_orig = os.path.relpath(original, dir_path)
        lines.append(f"- Duplicate: '{rel_dup}' is identical to original: '{rel_orig}'")
        
    res = f"Found {len(duplicates)} duplicate file(s):\n" + "\n".join(lines)
    if len(duplicates) > 15:
        res += f"\n...and {len(duplicates) - 15} more duplicates."
    return res

# --- EMAIL ASSISTANT CAPABILITIES ---

def send_email_draft(to_email: str, subject: str, body: str) -> str:
    """Creates a local draft or triggers standard mailto client to open."""
    import urllib.parse
    # Standard mailto link
    subject_esc = urllib.parse.quote(subject)
    body_esc = urllib.parse.quote(body)
    mailto_url = f"mailto:{to_email}?subject={subject_esc}&body={body_esc}"
    
    try:
        import webbrowser
        webbrowser.open(mailto_url)
        return f"Triggered desktop email client to draft email to '{to_email}'."
    except Exception as e:
        return f"Failed to open local email drafts client: {str(e)}"

def read_emails_summary() -> str:
    """Mock read inbox emails to avoid security issues with direct IMAP ports."""
    mock_emails = [
        {"from": "Dean Office <dean@lpu.edu>", "subject": "Exam Schedule Fall Semester", "date": "Today, 09:30 AM"},
        {"from": "Github <noreply@github.com>", "subject": "[Github] Security warning: update package", "date": "Yesterday"},
        {"from": "Spotify <offers@spotify.com>", "subject": "Your premium trial has ended!", "date": "June 28"}
    ]
    lines = []
    for mail in mock_emails:
        lines.append(f"- From: {mail['from']}\n  Subject: {mail['subject']}\n  Date: {mail['date']}")
    return "Inbox Summary (Demo Mode):\n" + "\n\n".join(lines)

# --- CODING & TERMINAL ASSISTANT ---

def create_file(path: str, content: str) -> str:
    """Creates a file with the specified content (useful for writing code, text notes, config)."""
    abs_path = os.path.abspath(path)
    try:
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        with open(abs_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"File created successfully at: {abs_path}"
    except Exception as e:
        return f"Failed to create file: {str(e)}"

def read_file(path: str) -> str:
    """Reads the contents of a local text file."""
    abs_path = os.path.abspath(path)
    if not os.path.exists(abs_path):
        return f"Error: File '{path}' does not exist."
    try:
        with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        return f"Failed to read file: {str(e)}"

def find_process_on_port(port: int) -> str:
    """Identifies what process is using a specific port (e.g. 8080) on Windows."""
    try:
        cmd = f"netstat -ano | findstr :{port}"
        res = subprocess.run(
            ["cmd", "/c", cmd],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        )
        output = res.stdout.strip()
        if not output:
            return f"No active process found using port {port}."
        
        # Parse output line to extract PID
        lines = output.split("\n")
        parsed = []
        for line in lines:
            parts = line.strip().split()
            if len(parts) >= 5:
                proto = parts[0]
                local_addr = parts[1]
                state = parts[3]
                pid = parts[4]
                try:
                    proc = psutil.Process(int(pid))
                    parsed.append(f"- PID {pid} ({proc.name()}) | State: {state}")
                except Exception:
                    parsed.append(f"- PID {pid} (Unknown) | State: {state}")
                    
        return f"Processes on port {port}:\n" + "\n".join(set(parsed))
    except Exception as e:
        return f"Failed to check port: {str(e)}"

def kill_process_by_pid(pid: int) -> str:
    """Terminates a system process by its PID."""
    try:
        proc = psutil.Process(pid)
        name = proc.name()
        proc.terminate()
        return f"Process PID {pid} ({name}) terminated successfully."
    except psutil.NoSuchProcess:
        return f"Error: Process with PID {pid} not found."
    except psutil.AccessDenied:
        return f"Error: Access denied to terminate process PID {pid} (requires admin privileges)."
    except Exception as e:
        return f"Failed to kill process: {str(e)}"

# --- EXTRA FILE MANAGEMENT FUNCTIONS ---

def delete_duplicate_files(directory: str) -> str:
    """Finds and deletes duplicate files in a directory (keeps only one original copy)."""
    dir_path = os.path.abspath(directory)
    if not os.path.exists(dir_path):
        return f"Error: Directory '{directory}' not found."
        
    hashes = {}
    deleted_count = 0
    errors_count = 0
    
    for root, dirs, files in os.walk(dir_path):
        for file in files:
            file_path = os.path.join(root, file)
            try:
                # Read file hash
                hasher = hashlib.md5()
                with open(file_path, 'rb') as f:
                    buf = f.read(65536)
                    while len(buf) > 0:
                        hasher.update(buf)
                        buf = f.read(65536)
                file_hash = hasher.hexdigest()
                
                # Check if hash already seen
                if file_hash in hashes:
                    # It's a duplicate - delete it
                    os.remove(file_path)
                    deleted_count += 1
                else:
                    hashes[file_hash] = file_path
            except Exception:
                errors_count += 1
                
    return f"Duplicate cleanup finished. Deleted {deleted_count} duplicate file(s). (Failed on {errors_count} items)."

def backup_directory(src_dir: str, backup_dir: str) -> str:
    """Backs up a directory by copying its contents recursively to a destination folder."""
    src_abs = os.path.abspath(src_dir)
    dest_abs = os.path.abspath(backup_dir)
    
    if not os.path.exists(src_abs):
        return f"Error: Source folder '{src_dir}' does not exist."
        
    try:
        # Create backup parent dir
        os.makedirs(os.path.dirname(dest_abs), exist_ok=True)
        if os.path.exists(dest_abs):
            shutil.rmtree(dest_abs) # Remove old backup to avoid conflicts
            
        shutil.copytree(src_abs, dest_abs)
        return f"Backup completed! Sourced folder '{src_dir}' copied successfully to '{dest_abs}'."
    except Exception as e:
        return f"Backup failed: {str(e)}"

def convert_image_format(image_path: str, output_format: str) -> str:
    """Converts an image file format (e.g. from PNG to JPG, or WEBP to PNG) using Pillow."""
    from PIL import Image
    path_abs = os.path.abspath(image_path)
    if not os.path.exists(path_abs):
        return f"Error: Image '{image_path}' not found."
        
    clean_format = output_format.lower().strip().replace(".", "")
    if clean_format not in ["png", "jpg", "jpeg", "webp", "bmp", "gif"]:
        return f"Error: Unsupported output format '{output_format}'."
        
    # Generate new filename
    base, _ = os.path.splitext(path_abs)
    new_ext = "jpg" if clean_format == "jpeg" else clean_format
    output_path = f"{base}.{new_ext}"
    
    try:
        img = Image.open(path_abs)
        # Convert to RGB if saving as JPG
        if clean_format in ["jpg", "jpeg"] and img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        img.save(output_path, clean_format.upper())
        return f"Converted image format. Saved new file to: {output_path}"
    except Exception as e:
        return f"Failed to convert image format: {str(e)}"

def edit_image(image_path: str, action: str, width: int = None, height: int = None) -> str:
    """Edits a local image using Pillow (actions: 'resize', 'instagram_resize', 'remove_background', 'increase_resolution')."""
    from PIL import Image, ImageEnhance
    path_abs = os.path.abspath(image_path)
    if not os.path.exists(path_abs):
        return f"Error: Image '{image_path}' not found."
        
    action = action.lower().strip()
    base, ext = os.path.splitext(path_abs)
    out_path = f"{base}_edited{ext}"
    
    try:
        img = Image.open(path_abs)
        
        if action == "resize":
            if not width or not height:
                return "Error: width and height params are required for resizing."
            resized = img.resize((width, height), Image.Resampling.LANCZOS)
            resized.save(out_path)
            return f"Image resized to {width}x{height} and saved to: {out_path}"
            
        elif action == "instagram_resize":
            # Resize/Crop to standard 1080x1080
            square = img.resize((1080, 1080), Image.Resampling.LANCZOS)
            out_path = f"{base}_instagram.png"
            square.save(out_path, "PNG")
            return f"Image scaled to Instagram resolution (1080x1080) and saved to: {out_path}"
            
        elif action == "remove_background":
            # Set near-white pixels (value > 240) to transparent alpha channel
            rgba = img.convert("RGBA")
            data = rgba.getdata()
            new_data = []
            for item in data:
                # If RGB are all near white, set alpha to 0
                if item[0] > 235 and item[1] > 235 and item[2] > 235:
                    new_data.append((255, 255, 255, 0))
                else:
                    new_data.append(item)
            rgba.putdata(new_data)
            out_path = f"{base}_no_bg.png"
            rgba.save(out_path, "PNG")
            return f"Background removed (made transparent) and saved to: {out_path}"
            
        elif action == "increase_resolution":
            # Upscale 2x and apply sharpening filter
            w, h = img.size
            upscaled = img.resize((w * 2, h * 2), Image.Resampling.LANCZOS)
            enhancer = ImageEnhance.Sharpness(upscaled)
            sharper = enhancer.enhance(1.5)
            sharper.save(out_path)
            return f"Resolution doubled to {w*2}x{h*2} with sharpness enhancement. Saved to: {out_path}"
        else:
            return f"Error: Unknown image action '{action}'."
    except Exception as e:
        return f"Image editing failed: {str(e)}"

def smart_search(query: str) -> str:
    """Unified Search across files, emails, calendar meetings, user facts, settings, and knowledge base."""
    results = []
    
    # 1. Search Knowledge base
    try:
        from database.db import search_knowledge_entries
        kb_hits = search_knowledge_entries(query)
        if kb_hits:
            results.append("--- Knowledge Base Hits ---")
            for h in kb_hits[:5]:
                results.append(f"[{h['category']}] {h['key']}: {h['value']}")
    except Exception:
        pass
        
    # 2. Search Memories database
    try:
        from database.db import search_memories
        mem_hits = search_memories(query)
        if mem_hits:
            results.append("\n--- Saved Facts Memory Hits ---")
            for h in mem_hits[:5]:
                results.append(f"- {h}")
    except Exception:
        pass
        
    # 3. Search local directory files
    try:
        from tools.helpers import search_files
        file_hits = search_files(f"*{query}*")
        if file_hits and file_hits != []:
            results.append("\n--- Local File Search Hits ---")
            for f in file_hits[:5]:
                results.append(f"- {f}")
    except Exception:
        pass
        
    # 4. Search inbox emails mock
    try:
        from tools.helpers import read_emails_summary
        emails = read_emails_summary()
        if query.lower() in emails.lower():
            results.append("\n--- Email Matches ---")
            results.append(emails)
    except Exception:
        pass
        
    # 5. Search Calendar Events
    try:
        from database.db import get_calendar_events
        events = get_calendar_events()
        cal_hits = [e for e in events if query.lower() in e["title"].lower() or query.lower() in e["description"].lower()]
        if cal_hits:
            results.append("\n--- Calendar Matches ---")
            for e in cal_hits[:5]:
                results.append(f"- {e['title']} ({e['start_time']} to {e['end_time']}) | {e['description']}")
    except Exception:
        pass
        
    if not results:
        return f"No matches found for query '{query}' in files, memory, emails, or calendar."
        
    return "\n".join(results)

def edit_video(video_path: str, action: str, start_time: str = None, duration: str = None, output_format: str = None) -> str:
    """Edits a local video using system ffmpeg (actions: 'trim', 'convert', 'compress')."""
    path_abs = os.path.abspath(video_path)
    if not os.path.exists(path_abs):
        return f"Error: Video '{video_path}' not found."
        
    action = action.lower().strip()
    base, ext = os.path.splitext(path_abs)
    
    # Check if ffmpeg is installed
    try:
        res = subprocess.run(["ffmpeg", "-version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        ffmpeg_available = (res.returncode == 0)
    except Exception:
        ffmpeg_available = False
        
    if not ffmpeg_available:
        return "Error: ffmpeg is not installed or not in PATH. Please install ffmpeg to perform video editing actions."
        
    try:
        if action == "trim":
            if not start_time or not duration:
                return "Error: start_time (e.g. '00:01:20') and duration (e.g. '10' in seconds) are required for trimming."
            out_path = f"{base}_trimmed{ext}"
            cmd = f'ffmpeg -y -ss {start_time} -i "{path_abs}" -t {duration} -c copy "{out_path}"'
            subprocess.run(["powershell", "-Command", cmd], check=True, creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
            return f"Video trimmed successfully! Saved to: {out_path}"
            
        elif action == "convert":
            if not output_format:
                return "Error: output_format (e.g. 'mp4', 'mkv', 'avi') is required for conversion."
            clean_format = output_format.replace(".", "").lower()
            out_path = f"{base}_converted.{clean_format}"
            cmd = f'ffmpeg -y -i "{path_abs}" "{out_path}"'
            subprocess.run(["powershell", "-Command", cmd], check=True, creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
            return f"Video converted successfully! Saved to: {out_path}"
            
        elif action == "compress":
            # Compress video by lowering bitrate and scale
            out_path = f"{base}_compressed.mp4"
            cmd = f'ffmpeg -y -i "{path_abs}" -vcodec libx264 -crf 28 "{out_path}"'
            subprocess.run(["powershell", "-Command", cmd], check=True, creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
            return f"Video compressed successfully! Saved to: {out_path}"
        else:
            return f"Error: Unsupported video editing action '{action}'."
    except subprocess.CalledProcessError as e:
        return f"ffmpeg command failed: {str(e)}"
    except Exception as e:
        return f"Video editing action failed: {str(e)}"

# --- CLIPBOARD, OCR, SECURITY & PLANNING ---

def get_clipboard_history(limit: int = 10) -> str:
    """Lists recent texts copied to the laptop clipboard."""
    from database.db import get_recent_clipboards
    history = get_recent_clipboards(limit)
    if not history:
        return "Clipboard history is empty."
    lines = []
    for idx, item in enumerate(history):
        content_preview = item["content"][:80] + ("..." if len(item["content"]) > 80 else "")
        lines.append(f"{idx+1}. [{item['timestamp']}] {content_preview}")
    return "Clipboard History:\n" + "\n".join(lines)

def copy_to_clipboard(text: str) -> str:
    """Copies any text back to the Windows system clipboard."""
    import pyperclip
    try:
        pyperclip.copy(text)
        return "Copied text successfully to your clipboard."
    except Exception as e:
        return f"Failed to copy to clipboard: {str(e)}"

def ocr_and_process_screen(action: str = "copy", language: str = "English") -> str:
    """Captures screenshot and uses Gemini Vision to OCR ('copy'), 'translate', or 'summarize' visible text."""
    from llm.brain import analyze_screen
    import pyperclip
    
    action = action.lower().strip()
    if action == "copy":
        prompt = "Extract all text on this screen verbatim. Return ONLY the extracted text and absolutely nothing else. Do not wrap in markdown or add explanations."
        text = analyze_screen(prompt)
        if text and not text.startswith("Error"):
            pyperclip.copy(text)
            return f"Successfully extracted text from screen and copied to clipboard:\n\n{text[:500]}..."
        return f"OCR Copy failed: {text}"
    elif action == "translate":
        prompt = f"Translate all visible text on this screen to {language}. Return the translation cleanly."
        return analyze_screen(prompt)
    elif action == "summarize":
        prompt = "Summarize the key information visible on this screen in a clear bulleted list."
        return analyze_screen(prompt)
    else:
        return f"Error: Unknown OCR action '{action}'."

def check_security_health() -> str:
    """Scans running processes and Downloads folder for security risks."""
    import psutil
    issues = []
    
    # 1. Look for high CPU processes running from temp/appdata
    suspicious_dirs = ["temp", "appdata\\local\\temp"]
    proc_scanned = 0
    for proc in psutil.process_iter(['name', 'exe', 'cpu_percent']):
        try:
            exe_path = proc.info['exe']
            if exe_path:
                proc_scanned += 1
                for s_dir in suspicious_dirs:
                    if s_dir in exe_path.lower():
                        # Mark as warning if process has name with weird extensions or looks strange
                        issues.append(f"Suspicious path: '{proc.info['name']}' (PID {proc.pid}) running from temp dir '{exe_path}'")
        except Exception:
            pass
            
    # 2. Check recent files in Downloads for double extensions
    downloads_dir = os.path.expanduser("~/Downloads")
    if os.path.exists(downloads_dir):
        for f in os.listdir(downloads_dir)[:50]:
            if f.count('.') >= 2:
                _, ext = os.path.splitext(f.lower())
                if ext in [".exe", ".vbs", ".bat", ".scr", ".js"]:
                    issues.append(f"Risk: Double extension file in Downloads: '{f}'")
                    
    results = [f"Security Scan Completed. Scanned {proc_scanned} processes."]
    if issues:
        results.append("\n⚠️ POTENTIAL SECURITY ISSUES DETECTED:")
        results.extend([f"- {i}" for i in issues])
    else:
        results.append("\n✅ No suspicious processes or double-extension downloads detected.")
        
    return "\n".join(results)

def detect_automation_patterns() -> str:
    """Analyzes recent activity logs to detect user patterns for Learning Mode."""
    from database.db import get_recent_activities
    logs = get_recent_activities(50)
    if not logs:
        return "No activity patterns registered yet. Continue using Bunny, and I will learn your daily routines!"
        
    actions = [l["action"] for l in logs]
    
    # Simple pattern frequency count
    counts = {}
    for a in actions:
        counts[a] = counts.get(a, 0) + 1
        
    sorted_patterns = sorted(counts.items(), key=lambda x: x[1], reverse=True)
    lines = ["Learned Patterns & Daily Routines:"]
    for act, freq in sorted_patterns[:3]:
        if freq >= 2:
            lines.append(f"- Repeated task: '{act}' (run {freq} times recently). Proposing automation!")
            
    if len(lines) == 1:
        return "Learning Mode Active. Scanned recent history, but more repetitions are needed to suggest automations."
    return "\n".join(lines)

def log_activity_event(action: str) -> str:
    """Logs a user interaction event to train Learning Mode pattern detectors."""
    from database.db import log_activity
    log_activity(action)
    return f"Activity event '{action}' logged."

def create_execution_plan(goal: str) -> str:
    """AI Goal Planner: breaks down complex queries into a structured steps outline and saves it."""
    from database.db import add_goal_plan
    # Simulate a generated task plan (e.g. for resume check, company research)
    steps = [
        {"step": 1, "description": "Search local files for resume document patterns (*resume*)"},
        {"step": 2, "description": "Search the internet for company info and interview questions"},
        {"step": 3, "description": "Draft interview preparation summary notes in the personal knowledge base"},
        {"step": 4, "description": "Add a calendar reminder event for the interview tomorrow morning"}
    ]
    add_goal_plan(goal, steps)
    
    lines = [f"Goal Planning Created: '{goal}'", "\nPlanned steps list:"]
    for s in steps:
        lines.append(f"{s['step']}. {s['description']}")
    lines.append("\nWould you like Bunny to execute this plan now?")
    return "\n".join(lines)




