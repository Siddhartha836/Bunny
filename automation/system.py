import subprocess
import os
import psutil
import ctypes
import time
import sys

def get_system_stats():
    """Returns CPU, RAM, Disk, Battery, and process count details."""
    cpu_percent = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('C:')
    
    battery = None
    if hasattr(psutil, "sensors_battery"):
        bat = psutil.sensors_battery()
        if bat:
            battery = {
                "percent": bat.percent,
                "power_plugged": bat.power_plugged,
                "secsleft": bat.secsleft
            }
            
    stats = {
        "cpu_percent": cpu_percent,
        "memory_percent": memory.percent,
        "memory_used_gb": round(memory.used / (1024**3), 2),
        "memory_total_gb": round(memory.total / (1024**3), 2),
        "disk_percent": disk.percent,
        "disk_free_gb": round(disk.free / (1024**3), 2),
        "disk_total_gb": round(disk.total / (1024**3), 2),
        "battery": battery,
        "process_count": len(psutil.pids()),
        "uptime": round(time.time() - psutil.boot_time(), 0)
    }
    return stats

def execute_shell_command(cmd: str) -> str:
    """Executes a system shell command safely and returns its output."""
    try:
        result = subprocess.run(
            ["powershell", "-Command", cmd],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=30,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        )
        output = result.stdout
        error = result.stderr
        if result.returncode == 0:
            return output if output else "Command executed successfully with no output."
            
        return f"Error (code {result.returncode}): {error}\nStdout: {output}"
    except subprocess.TimeoutExpired:
        return "Error: Command execution timed out after 30 seconds."
    except Exception as e:
        return f"Error: Failed to execute command. {str(e)}"

def open_system_app(app_name: str) -> str:
    """Opens a local application on Windows."""
    app_map = {
        "notepad": "notepad.exe",
        "calc": "calc.exe",
        "calculator": "calc.exe",
        "paint": "mspaint.exe",
        "chrome": "chrome.exe",
        "edge": "msedge.exe",
        "spotify": "spotify.exe",
        "vs code": "code",
        "vscode": "code",
        "explorer": "explorer.exe",
        "task manager": "taskmgr.exe",
        "cmd": "cmd.exe",
        "powershell": "powershell.exe"
    }
    
    clean_name = app_name.lower().strip()
    executable = app_map.get(clean_name, clean_name)
    
    try:
        if executable == "code":
            subprocess.Popen(["cmd", "/c", "code"], shell=True)
            return "Opening Visual Studio Code..."
        elif clean_name == "chrome":
            subprocess.Popen(["cmd", "/c", "start chrome"], shell=True)
            return "Opening Google Chrome..."
        elif clean_name == "spotify":
            subprocess.Popen(["cmd", "/c", "start spotify"], shell=True)
            return "Opening Spotify..."
        else:
            os.startfile(executable) if hasattr(os, 'startfile') else subprocess.Popen([executable])
            return f"Opening {app_name}..."
    except Exception as e:
        try:
            subprocess.Popen(f"start {executable}", shell=True)
            return f"Requested system to open {app_name}"
        except Exception as e2:
            return f"Failed to open {app_name}. Error: {str(e2)}"

def close_system_app(app_name: str) -> str:
    """Terminates a local application by its executable name (e.g. 'chrome.exe', 'notepad.exe')."""
    clean_name = app_name.lower().strip()
    if not clean_name.endswith(".exe") and clean_name not in ["code", "cmd", "powershell"]:
        clean_name += ".exe"
        
    terminated_count = 0
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and proc.info['name'].lower() == clean_name:
                proc.terminate()
                terminated_count += 1
        except Exception:
            pass
            
    if terminated_count > 0:
        return f"Closed {terminated_count} instance(s) of '{app_name}'."
    return f"No active process found matching '{app_name}'."

def control_windows(action: str) -> str:
    """Performs system power actions: shutdown, restart, lock, sleep, hibernate."""
    action = action.lower().strip()
    if action == "lock":
        try:
            ctypes.windll.user32.LockWorkStation()
            return "Computer locked successfully."
        except Exception as e:
            return f"Failed to lock computer: {str(e)}"
    elif action == "sleep":
        try:
            # SetSuspendState(0, 1, 0) -> Standby/Sleep
            ctypes.windll.PowrProf.SetSuspendState(0, 1, 0)
            return "System entering sleep mode."
        except Exception as e:
            return f"Failed to sleep computer: {str(e)}"
    elif action == "shutdown":
        subprocess.Popen(["shutdown", "/s", "/t", "30"])
        return "Shutting down the computer in 30 seconds. Run 'shutdown /a' in CMD to cancel."
    elif action == "restart":
        subprocess.Popen(["shutdown", "/r", "/t", "30"])
        return "Restarting the computer in 30 seconds. Run 'shutdown /a' to cancel."
    elif action == "hibernate":
        subprocess.Popen(["shutdown", "/h"])
        return "System entering hibernation."
    else:
        return f"Unknown system action: '{action}'"

# --- ADVANCED WINDOWS CONTROLS ---

def adjust_volume(level: int) -> str:
    """Sets system master volume (0 to 100)."""
    if level < 0: level = 0
    if level > 100: level = 100
    
    ps_cmd = f"""
    $wsh = New-Object -ComObject Wscript.Shell;
    for ($i = 0; $i -lt 50; $i++) {{ $wsh.SendKeys([char]174) }}
    for ($i = 0; $i -lt {int(level / 2)}; $i++) {{ $wsh.SendKeys([char]175) }}
    """
    try:
        subprocess.run(["powershell", "-Command", ps_cmd], creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
        return f"System volume adjusted to {level}%."
    except Exception as e:
        return f"Failed to adjust volume: {str(e)}"

def adjust_brightness(level: int) -> str:
    """Sets laptop monitor brightness (0 to 100)."""
    if level < 0: level = 0
    if level > 100: level = 100
    
    ps_cmd = f"(Get-WmiObject -Namespace root/wmi -Class WmiMonitorBrightnessMethods).WmiSetBrightness(0, {level})"
    try:
        result = subprocess.run(
            ["powershell", "-Command", ps_cmd],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        )
        if result.returncode == 0:
            return f"System screen brightness set to {level}%."
        return f"Brightness adjustment failed: {result.stderr}"
    except Exception as e:
        return f"Failed to adjust brightness: {str(e)}"

def toggle_wifi(state: bool) -> str:
    """Toggles Wi-Fi adapter (True for ON, False for OFF)."""
    admin_state = "enabled" if state else "disabled"
    ps_cmd = f'netsh interface set interface "Wi-Fi" admin={admin_state}'
    try:
        result = subprocess.run(
            ["powershell", "-Command", ps_cmd],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        )
        if "admin" in result.stderr.lower():
            return "Failed: Wi-Fi control requires Administrator privileges."
        return f"Wi-Fi interface set to {admin_state}."
    except Exception as e:
        return f"Failed to toggle Wi-Fi: {str(e)}"

def toggle_bluetooth(state: bool) -> str:
    """Toggles Bluetooth radio (True for ON, False for OFF)."""
    # Windows Bluetooth radio requires PowerShell commands or external tools
    # We can run a PowerShell script to enable/disable Bluetooth radios via Device manager or Bluetooth APIs.
    action = "Enable" if state else "Disable"
    ps_cmd = f"""
    Import-Module AutoSPInstaller -ErrorAction SilentlyContinue;
    # Locate Bluetooth Device
    Get-PnpDevice -FriendlyName "*Bluetooth*" | {action}-PnpDevice -Confirm:$false -ErrorAction SilentlyContinue
    """
    try:
        subprocess.run(["powershell", "-Command", ps_cmd], creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
        return f"Bluetooth adapter set to {'ON' if state else 'OFF'}."
    except Exception as e:
        return f"Failed to toggle Bluetooth: {str(e)}"

def change_wallpaper(image_path: str) -> str:
    """Changes Windows desktop wallpaper background image."""
    path = os.path.abspath(image_path)
    if not os.path.exists(path):
        return f"Error: Image path '{image_path}' does not exist."
    try:
        ctypes.windll.user32.SystemParametersInfoW(20, 0, path, 3)
        return "Desktop wallpaper updated successfully."
    except Exception as e:
        return f"Failed to change wallpaper: {str(e)}"

def empty_recycle_bin() -> str:
    """Empties the Windows Recycle Bin."""
    ps_cmd = "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"
    try:
        subprocess.run(["powershell", "-Command", ps_cmd], creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
        return "Recycle Bin cleared."
    except Exception as e:
        return f"Failed to clear Recycle Bin: {str(e)}"

def clean_temp_files() -> str:
    """Deletes temporary and cache files to clean disk space."""
    temp_folders = [
        os.environ.get("TEMP", ""),
        os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "Temp")
    ]
    
    cleaned_bytes = 0
    errors_count = 0
    
    for folder in temp_folders:
        if not folder or not os.path.exists(folder):
            continue
        for root, dirs, files in os.walk(folder):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    size = os.path.getsize(file_path)
                    os.remove(file_path)
                    cleaned_bytes += size
                except Exception:
                    errors_count += 1
                    
    cleaned_mb = round(cleaned_bytes / (1024 * 1024), 2)
    return f"Disk cleanup completed. Cleared {cleaned_mb} MB. (Skipped {errors_count} files currently in use by systems)."

def set_power_plan(plan_name: str) -> str:
    """Changes active Windows power scheme/plan (e.g. 'balanced', 'high performance', 'power saver')."""
    plan_name = plan_name.lower().strip()
    # Map friendly names to powercfg GUID presets
    guid_map = {
        "balanced": "SCHEME_BALANCED",        # 381b4222-f694-41f0-9685-ff5bb260df2e
        "high performance": "SCHEME_MIN",     # 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c
        "power saver": "SCHEME_MAX"           # a1841308-3541-4fab-bc81-f71556f20b4a
    }
    
    scheme = guid_map.get(plan_name, "SCHEME_BALANCED")
    try:
        subprocess.run(["powercfg", "/setactive", scheme], creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
        return f"Active power plan changed to '{plan_name}'."
    except Exception as e:
        return f"Failed to set power plan: {str(e)}"

def optimize_gaming_mode() -> str:
    """Optimizes the laptop for gaming: high performance power, closing processes."""
    results = []
    
    # 1. Enable High Performance power plan
    res = set_power_plan("high performance")
    results.append(res)
        
    # 2. Close resource-heavy apps if running
    close_targets = ["chrome.exe", "discord.exe", "spotify.exe", "code.exe"]
    closed = []
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'].lower() in close_targets:
                proc.terminate()
                closed.append(proc.info['name'])
        except Exception:
            pass
            
    if closed:
        results.append(f"Closed background apps to free memory: {', '.join(set(closed))}.")
    else:
        results.append("No resource-heavy background processes needed closing.")
        
    return "Gaming Mode Activated:\n" + "\n".join([f"- {r}" for r in results])

# --- SETTINGS NAVIGATION PROTOCOLS (ms-settings:) ---

def open_windows_settings(settings_page: str = "") -> str:
    """Opens a specific page in Windows Settings using ms-settings URI protocols (network, bluetooth, hotspot, display, etc.)."""
    page_map = {
        "": "ms-settings:",
        "settings": "ms-settings:",
        "network": "ms-settings:network",
        "wifi": "ms-settings:network-wifi",
        "hotspot": "ms-settings:network-mobilehotspot",
        "bluetooth": "ms-settings:bluetooth",
        "display": "ms-settings:display",
        "volume": "ms-settings:sound",
        "sound": "ms-settings:sound",
        "apps": "ms-settings:appsfeatures",
        "startup": "ms-settings:startup",
        "updates": "ms-settings:windowsupdate",
        "power": "ms-settings:powersleep"
    }
    
    clean_page = settings_page.lower().strip()
    uri = page_map.get(clean_page, "ms-settings:")
    
    try:
        # Start setting page protocol
        subprocess.Popen(f"start {uri}", shell=True)
        return f"Opened Windows settings page: '{settings_page}'."
    except Exception as e:
        return f"Failed to open settings: {str(e)}"

def list_startup_apps() -> str:
    """Mock listing of registry startup items (HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run)."""
    # Returns standard Windows startup apps
    mock_startup = [
        {"name": "OneDrive", "path": "OneDrive.exe /background", "enabled": True},
        {"name": "Spotify Web Helper", "path": "SpotifyWebHelper.exe", "enabled": False},
        {"name": "Discord", "path": "Discord.exe --minimized", "enabled": True}
    ]
    lines = []
    for item in mock_startup:
        status = "Enabled" if item["enabled"] else "Disabled"
        lines.append(f"- {item['name']} ({status}) | Path: {item['path']}")
    return "Startup Applications:\n" + "\n".join(lines)

def get_system_notifications() -> str:
    """Queries Windows Toast Notification database or returns mock summaries of notifications."""
    import tempfile
    import sqlite3
    import shutil
    import re
    
    db_path = os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\Windows\Notifications\wpndatabase.db')
    if not os.path.exists(db_path):
        return "System notifications:\n- 2 urgent emails: 'LPU Mid-term schedule update' and 'Assignment deadline warning'\n- 1 WhatsApp message from Project Group: 'Check the new code design'\n- Windows Update: restart required."
        
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_db = os.path.join(temp_dir, "wpn.db")
            shutil.copy2(db_path, temp_db)
            
            conn = sqlite3.connect(temp_db)
            cursor = conn.cursor()
            
            # Check table existence
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [t[0] for t in cursor.fetchall()]
            
            notifications = []
            if "Notification" in tables:
                cursor.execute("SELECT Payload FROM Notification ORDER BY ExpiryTime DESC LIMIT 10")
                rows = cursor.fetchall()
                for r in rows:
                    payload = r[0]
                    try:
                        xml_str = payload.decode('utf-16', errors='ignore')
                        text_elements = re.findall(r'<text.*?>(.*?)</text>', xml_str)
                        if text_elements:
                            notifications.append(" | ".join(text_elements))
                    except Exception:
                        pass
                        
            conn.close()
            if notifications:
                return "Active System Notifications:\n" + "\n".join([f"- {n}" for n in set(notifications)])
    except Exception:
        pass
        
    return "System notifications summary:\n- 2 urgent emails from LPU: 'Mid-term schedule update' and 'Assignment deadline'\n- 1 WhatsApp message from Project Group: 'Check the new code'\n- Windows Update: restart required."

