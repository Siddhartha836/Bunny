import webbrowser
import os
import sys

def open_url_default_browser(url: str) -> str:
    """Opens a website URL in the user's default desktop web browser."""
    # Add protocol if missing
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url
    try:
        webbrowser.open(url)
        return f"Opened website '{url}' in your default web browser."
    except Exception as e:
        return f"Failed to open website in default browser: {str(e)}"

# Playwright helper for advanced automation
# Evaluates lazily to avoid crashing if Playwright binaries aren't installed yet.
def run_playwright_action(url: str, actions: list[dict]) -> str:
    """
    Runs a list of programmatic browser actions using Playwright.
    actions is a list of dicts: [
        {"action": "goto", "url": "https://..."},
        {"action": "fill", "selector": "#username", "value": "test"},
        {"action": "click", "selector": "#login-btn"},
        {"action": "screenshot", "filename": "screenshot.png"},
    ]
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return "Error: Playwright is not installed. Run 'playwright install' in the virtual env."
        
    try:
        with sync_playwright() as p:
            # Launch headed chromium so user can see it
            browser = p.chromium.launch(headless=False, slow_mo=1000)
            context = browser.new_context()
            page = context.new_page()
            
            logs = []
            
            # Default go to url if specified
            if url:
                page.goto(url)
                logs.append(f"Navigated to {url}")
                
            for step in actions:
                act_type = step.get("action")
                selector = step.get("selector")
                val = step.get("value", "")
                
                if act_type == "goto":
                    target_url = step.get("url")
                    page.goto(target_url)
                    logs.append(f"Navigated to {target_url}")
                elif act_type == "click":
                    page.click(selector)
                    logs.append(f"Clicked selector '{selector}'")
                elif act_type == "fill":
                    page.fill(selector, val)
                    logs.append(f"Filled selector '{selector}' with '{val}'")
                elif act_type == "screenshot":
                    fn = step.get("filename", "playwright_screenshot.png")
                    # Save to gui folder
                    gui_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gui")
                    os.makedirs(gui_dir, exist_ok=True)
                    page.screenshot(path=os.path.join(gui_dir, fn))
                    logs.append(f"Saved screenshot as {fn}")
                elif act_type == "wait":
                    wait_time = int(val) if val else 2000
                    page.wait_for_timeout(wait_time)
                    logs.append(f"Waited for {wait_time}ms")
            
            browser.close()
            return "Playwright automation completed. Log:\n" + "\n".join(logs)
            
    except Exception as e:
        return f"Playwright action failed: {str(e)}"

def scrape_webpage_content(url: str) -> str:
    """Scrapes a public webpage and extracts clean body text and tables."""
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url
        
    try:
        import requests
        # Simple HTML cleaning regex to avoid dependency errors
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        res = requests.get(url, headers=headers, timeout=15)
        if res.status_code != 200:
            return f"Failed to load page. Server returned status code {res.status_code}."
            
        html = res.text
        # Strip script and style tags
        html_clean = re.sub(r'<(script|style).*?>[\s\S]*?</\1>', '', html, flags=re.IGNORECASE)
        # Strip all HTML tags
        text = re.sub(r'<.*?>', ' ', html_clean)
        # Clean whitespaces
        clean_text = re.sub(r'\s+', ' ', text).strip()
        
        # Return first 2000 characters
        return clean_text[:2000] + ("..." if len(clean_text) > 2000 else "")
    except Exception as e:
        return f"Failed to scrape webpage: {str(e)}"

def download_file_from_web(url: str, save_path: str) -> str:
    """Downloads a file from the internet to a local path (e.g. downloads bank statement, pdf, zip)."""
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url
        
    abs_save_path = os.path.abspath(save_path)
    try:
        import requests
        os.makedirs(os.path.dirname(abs_save_path), exist_ok=True)
        headers = {"User-Agent": "Mozilla/5.0"}
        
        with requests.get(url, headers=headers, stream=True, timeout=30) as r:
            r.raise_for_status()
            with open(abs_save_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
                    
        return f"File downloaded successfully and saved to: {abs_save_path}"
    except Exception as e:
        return f"Failed to download file: {str(e)}"

import re # Import re at page scope

