# 🐰 Bunny: Cute AI Voice Assistant & Jarvis HUD Dashboard

Bunny is a state-of-the-art personal AI assistant that features a stunning, high-performance holographic visual interface, vibrant RGB styled layouts, interactive circular gauges, and a reactive, cute anime-style mascot with multiple emotional states.

Inspired by Iron Man's Jarvis, Bunny can speak, process voice commands natively, run system diagnostic scripts, control background system tasks, manage calendars and clipboard history, and synchronize memories across an SQLite database.

---

## 🎨 Visual Preview

### 📊 System Control Dashboard
![Dashboard UI](gui/dashboard.png)

### 🎙️ Fullscreen Holographic Voice Mode
![Voice Mode UI](gui/voice_mode.png)

---

## 🚀 Key Features

1. **Reactive Anime Mascot**: A cute transparent chibi bunny girl avatar with 5 distinct states:
   - **Idle**: Looking cute and breathing naturally.
   - **Listening**: Leaning forward with ears perked up.
   - **Thinking**: Puzzled and computing.
   - **Speaking**: Mouth moving in sync with voice output.
   - **Happy**: Glowing with joy when task completes.
2. **Circular HUD Gauges**: Neon styled drop-shadow gauges monitoring real-time system CPU & RAM load via WebSockets.
3. **Advanced Tool Execution**: Bunny can trigger local desktop automation scripts (mouse movements, keystrokes, screenshots, and system volume control).
4. **Local Voice Output**: Clean, custom speech generated locally using `edge-tts` (supports voice pack settings).
5. **SQLite Persistent Memory**: Stores preferences, conversation logs, memories, security logs, and calendar items.
6. **Clipboard Monitoring Loop**: Scans the system clipboard (privately and securely) to capture links or code for instant contextual answers.

---

## 🛠️ Installation & Setup

### Prerequisites
Make sure you have the following installed on your machine:
- **Python 3.10+**
- **Git**
- **Google Chrome** or any modern web browser

### 1. Clone the Repository
Open a terminal and clone this repository to your local machine:
```bash
git clone https://github.com/Siddhartha836/Bunny.git
cd Bunny
```

### 2. Configure Virtual Environment & Dependencies
Create and activate a virtual environment, then install required packages:
```bash
# Create virtual environment
python -m venv .venv

# Activate on Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Or Windows (CMD)
.venv\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt
```

### 3. Setup Gemini API Key
To interact with Bunny's LLM brain, you need a free API key from Google AI Studio:
1. Go to [Google AI Studio](https://aistudio.google.com/).
2. Click **Get API key**.
3. Create a new API Key and copy it.
4. Launch the Bunny Dashboard (see below).
5. Open the **Settings Modal** (gear icon in the top right of the dashboard), paste your Gemini API Key in the designated field, and click **Save**. The dashboard will securely synchronize the key to `preferences.db`.

---

## 💻 How to Run

### Start the Server
Run the FastAPI web backend:
```bash
python app.py
```
Upon startup, the script will:
- Initialize the local database schema.
- Bind the web server to `http://127.0.0.1:8000`.
- Spin up a background clipboard listener thread.
- Boot up a local secure public tunnel via `Tunnelmole` (printing your unique public URL).
- Automatically open `http://127.0.0.1:8000` in your default browser.

### Using the App
- **Dashboard View**: Interact with database records, review diagnostic stats, test clipboard actions, and toggle options.
- **Voice Mode**: Click the **Voice Mode** navigation link in the sidebar to open the fullscreen HUD overlay. Allow browser microphone access when prompted, click the microphone button, and start conversing with Bunny natively!

---

## 📂 Project Architecture

- `app.py`: FastAPI server configuration, WebSocket server endpoint, static folder mounting, and runner triggers.
- `gui/`: Static files (HTML structure, styling, JS script logic, and companion mascot assets).
- `llm/brain.py`: Core Gemini LLM function calling, chat loops, and system instruction setups.
- `database/db.py`: SQLite connectivity wrapper and model schemas.
- `voice/tts.py`: Audio generator powered by `edge-tts` and player triggers.
- `automation/system.py` / `desktop.py`: Desktop macro controls, key bindings, and screenshot utilities.
- `start_bunny_suite.vbs`: Utility launcher script to run backend quietly.
