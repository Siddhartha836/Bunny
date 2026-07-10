import pyautogui
import os
import time

pyautogui.FAILSAFE = True  # Move mouse to upper-left to abort
pyautogui.PAUSE = 0.5      # Add a small pause after pyautogui actions

GUI_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gui")

def move_mouse(x: int, y: int):
    """Moves the mouse cursor to specific screen coordinates (x, y)."""
    try:
        pyautogui.moveTo(x, y, duration=0.5)
        return f"Moved mouse to ({x}, {y})"
    except Exception as e:
        return f"Failed to move mouse: {str(e)}"

def click_mouse(x: int, y: int, button: str = "left", clicks: int = 1):
    """Clicks the mouse at screen coordinates (x, y) with the specified button (left/right)."""
    try:
        pyautogui.click(x=x, y=y, button=button, clicks=clicks, duration=0.2)
        return f"Clicked {button} mouse button {clicks} time(s) at ({x}, {y})"
    except Exception as e:
        return f"Failed to click mouse: {str(e)}"

def type_keys(text: str):
    """Types a string of text using the keyboard."""
    try:
        pyautogui.write(text, interval=0.05)
        return f"Typed text: '{text}'"
    except Exception as e:
        return f"Failed to type keys: {str(e)}"

def press_hotkey(keys: list[str] | str):
    """Presses a hotkey combination (e.g. ['ctrl', 'c'] or 'enter')."""
    try:
        if isinstance(keys, str):
            pyautogui.press(keys)
            return f"Pressed key: '{keys}'"
        else:
            pyautogui.hotkey(*keys)
            return f"Pressed hotkey combo: {keys}"
    except Exception as e:
        return f"Failed to press hotkey: {str(e)}"

def take_screenshot(filename: str = "screenshot.png") -> str:
    """Takes a screenshot of the primary monitor and saves it to the GUI folder."""
    try:
        os.makedirs(GUI_DIR, exist_ok=True)
        screenshot_path = os.path.join(GUI_DIR, filename)
        
        # Remove old screenshot first
        if os.path.exists(screenshot_path):
            try:
                os.remove(screenshot_path)
            except Exception:
                pass
                
        # Take screenshot
        im = pyautogui.screenshot()
        im.save(screenshot_path)
        
        # Add a unique query param to bypass browser caching when loading in GUI
        unique_url = f"{filename}?t={int(time.time())}"
        return f"Screenshot saved successfully to {screenshot_path}. URL is /{unique_url}"
    except Exception as e:
        return f"Failed to take screenshot. Error: {str(e)}"

def control_media(action: str) -> str:
    """Controls laptop media playback: play, pause, next/skip, prev/previous, mute, volumeup, volumedown."""
    clean_action = action.lower().strip()
    key_map = {
        "play": "playpause",
        "pause": "playpause",
        "playpause": "playpause",
        "next": "nexttrack",
        "skip": "nexttrack",
        "prev": "prevtrack",
        "previous": "prevtrack",
        "mute": "volumemute",
        "volup": "volumeup",
        "volumedown": "volumedown",
        "voldown": "volumedown",
        "volumeup": "volumeup"
    }
    
    key = key_map.get(clean_action)
    if not key:
        return f"Error: Unsupported media control action '{action}'."
        
    try:
        pyautogui.press(key)
        return f"Media control command '{clean_action}' triggered."
    except Exception as e:
        return f"Failed to trigger media control: {str(e)}"

