let ws;
let isVoiceEnabled = true;
let isListening = false;
let recognition;

// DOM Elements
const connectionStatus = document.getElementById("connection-status");
const activeProvider = document.getElementById("active-provider");
const chatInput = document.getElementById("chat-input");
const btnSend = document.getElementById("btn-send");
const chatMessages = document.getElementById("chat-messages");
const consoleLogs = document.getElementById("console-logs");
const toolAlert = document.getElementById("tool-status-alert");
const toolAlertMsg = document.getElementById("tool-alert-msg");
const screenshotImg = document.getElementById("screenshot-img");

// Stats Elements
const statCpu = document.getElementById("stat-cpu");
const barCpu = document.getElementById("bar-cpu");
const statRam = document.getElementById("stat-ram");
const barRam = document.getElementById("bar-ram");
const statDisk = document.getElementById("stat-disk");
const barDisk = document.getElementById("bar-disk");
const statBattery = document.getElementById("stat-battery");
const barBattery = document.getElementById("bar-battery");
const statProcesses = document.getElementById("stat-processes");
const statUptime = document.getElementById("stat-uptime");

// Settings Elements
const selectProvider = document.getElementById("select-provider");
const inputOllamaModel = document.getElementById("input-ollama-model");
const inputGeminiKey = document.getElementById("input-gemini-key");
const selectVoice = document.getElementById("select-voice");
const checkSafeMode = document.getElementById("check-safe-mode");
const btnSaveSettings = document.getElementById("btn-save-settings");

const rowOllama = document.getElementById("row-ollama-model");
const rowGemini = document.getElementById("row-gemini-key");

// Connect WebSocket
function connectWebSocket() {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${protocol}//${window.location.host}/ws`;
  
  ws = new WebSocket(wsUrl);
  
  let pingInterval;
  
  ws.onopen = () => {
    connectionStatus.className = "status-badge connected";
    connectionStatus.innerHTML = `<span class="dot"></span> Backend Connected`;
    addConsoleLog("WebSocket connection established.", "success");
    
    // Heartbeat ping every 10 seconds to keep connection alive through tunnel gateways
    pingInterval = setInterval(() => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "ping" }));
      }
    }, 10000);
  };
  
  ws.onclose = () => {
    if (pingInterval) clearInterval(pingInterval);
    connectionStatus.className = "status-badge";
    connectionStatus.innerHTML = `<span class="dot" style="background:#ff0844"></span> Disconnected`;
    addConsoleLog("WebSocket connection closed. Retrying in 3 seconds...", "error");
    setTimeout(connectWebSocket, 3000);
  };
  
  ws.onerror = (err) => {
    console.error("WS Error:", err);
  };
  
  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === "pong") return;
    
    if (data.type === "chat_response") {
      hideToolAlert();
      appendMessage("bunny", data.content);
    } else if (data.type === "tool_start") {
      showToolAlert(`Executing: ${data.name}...`);
      addConsoleLog(`[TOOL CALL] Executing tool '${data.name}' with arguments: ${JSON.stringify(data.arguments)}`, "tool");
    } else if (data.type === "tool_log") {
      addConsoleLog(`[TOOL OUT] ${data.content}`, data.success ? "success" : "error");
      
      // Auto-update screenshot image if a screenshot was taken
      if (data.name === "take_screenshot" && data.success) {
        setTimeout(refreshScreenshot, 500);
      }
    } else if (data.type === "status_update") {
      addConsoleLog(data.content, "system");
    } else if (data.type === "request_permission") {
      // High risk action prompt
      const modal = document.getElementById("permission-modal");
      const actionName = document.getElementById("perm-action-name");
      const actionArgs = document.getElementById("perm-action-args");
      
      actionName.innerText = data.tool_name;
      actionArgs.innerText = JSON.stringify(data.args, null, 2);
      modal.classList.remove("hidden");
      
      const approveBtn = document.getElementById("btn-approve-perm");
      const rejectBtn = document.getElementById("btn-reject-perm");
      
      // Clear previous event listeners
      const newApproveBtn = approveBtn.cloneNode(true);
      const newRejectBtn = rejectBtn.cloneNode(true);
      approveBtn.parentNode.replaceChild(newApproveBtn, approveBtn);
      rejectBtn.parentNode.replaceChild(newRejectBtn, rejectBtn);
      
      newApproveBtn.addEventListener("click", () => {
        ws.send(JSON.stringify({
          type: "confirm_permission",
          approval_id: data.approval_id,
          approved: true
        }));
        modal.classList.add("hidden");
        addConsoleLog(`[SECURITY] High risk action '${data.tool_name}' APPROVED by user.`, "success");
      });
      
      newRejectBtn.addEventListener("click", () => {
        ws.send(JSON.stringify({
          type: "confirm_permission",
          approval_id: data.approval_id,
          approved: false
        }));
        modal.classList.add("hidden");
        addConsoleLog(`[SECURITY] High risk action '${data.tool_name}' REJECTED by user.`, "error");
      });
    }
  };
}

// Stats Polling
function fetchStats() {
  fetch("/api/status")
    .then(res => res.json())
    .then(data => {
      // CPU
      statCpu.innerText = `${data.cpu_percent}%`;
      const circleCpu = document.getElementById("circle-cpu");
      if (circleCpu) {
        const offset = 251.2 - (data.cpu_percent / 100) * 251.2;
        circleCpu.style.strokeDashoffset = offset;
      }
      
      // RAM
      statRam.innerText = `${data.memory_used_gb} GB`;
      const circleRam = document.getElementById("circle-ram");
      if (circleRam) {
        const offset = 251.2 - (data.memory_percent / 100) * 251.2;
        circleRam.style.strokeDashoffset = offset;
      }
      
      // Disk
      statDisk.innerText = `${data.disk_free_gb} GB free / ${data.disk_total_gb} GB`;
      barDisk.style.width = `${data.disk_percent}%`;
      
      // Battery
      if (data.battery) {
        const chargingStr = data.battery.power_plugged ? " (Charging)" : "";
        statBattery.innerText = `${data.battery.percent}%${chargingStr}`;
        barBattery.style.width = `${data.battery.percent}%`;
        if (data.battery.power_plugged) {
          barBattery.classList.add("progress-green");
        } else {
          barBattery.classList.remove("progress-green");
        }
      } else {
        statBattery.innerText = "No Battery";
        barBattery.style.width = "0%";
      }
      
      // Extra details
      statProcesses.innerText = data.process_count;
      
      const uptimeSecs = data.uptime;
      const hours = Math.floor(uptimeSecs / 3600);
      const minutes = Math.floor((uptimeSecs % 3600) / 60);
      statUptime.innerText = `${hours}h ${minutes}m`;
    })
    .catch(err => console.error("Error fetching stats:", err));
}

// Screenshot Refresher
function refreshScreenshot() {
  screenshotImg.src = `/gui/screenshot.png?t=${new Date().getTime()}`;
}

// Log Writer
function addConsoleLog(text, type = "system") {
  const line = document.createElement("div");
  line.className = `log-line ${type}`;
  
  const timestamp = new Date().toLocaleTimeString();
  line.innerText = `[${timestamp}] ${text}`;
  
  consoleLogs.appendChild(line);
  consoleLogs.scrollTop = consoleLogs.scrollHeight;
}

// Append Chat Message
function appendMessage(role, text) {
  const msgDiv = document.createElement("div");
  msgDiv.className = `message ${role}`;
  
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  if (role === "user") {
    avatar.innerText = "U";
  } else {
    avatar.classList.add("img-avatar");
    avatar.innerHTML = `<img src="/bunny_girl_happy.png" alt="Bunny">`;
  }
  
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  
  // Format code blocks simple markdown rendering
  let html = text;
  
  // Clean HTML escape to prevent XSS
  html = html
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
    
  // Format fenced code blocks ` ```python ... ``` `
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (match, lang, code) => {
    return `<pre><code class="language-${lang}">${code.trim()}</code></pre>`;
  });
  
  // Format inline code `code`
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
  
  // Format paragraph breaks
  html = html.split("\n\n").map(p => `<p>${p.replace(/\n/g, "<br>")}</p>`).join("");
  
  bubble.innerHTML = html;
  
  msgDiv.appendChild(avatar);
  msgDiv.appendChild(bubble);
  
  chatMessages.appendChild(msgDiv);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Show/Hide Tool status bars
function showToolAlert(msg) {
  toolAlertMsg.innerText = msg;
  toolAlert.classList.remove("hidden");
  const companionImg = document.querySelector(".companion-avatar-img");
  if (companionImg) {
    companionImg.src = "/bunny_girl_thinking.png";
  }
}

function hideToolAlert() {
  toolAlert.classList.add("hidden");
  const companionImg = document.querySelector(".companion-avatar-img");
  if (companionImg) {
    companionImg.src = "/bunny_girl.png";
  }
}

// Send Message
function sendMessage() {
  const text = chatInput.value.trim();
  if (!text) return;
  
  appendMessage("user", text);
  chatInput.value = "";
  
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({
      type: "chat_message",
      content: text,
      voice: isVoiceEnabled
    }));
    showToolAlert("Bunny is thinking...");
  } else {
    addConsoleLog("Error: WebSocket not connected. Check backend status.", "error");
  }
}

// Load Settings from Server
function loadSettings() {
  fetch("/api/settings")
    .then(res => res.json())
    .then(settings => {
      selectProvider.value = settings.llm_provider || "gemini";
      inputOllamaModel.value = settings.ollama_model || "qwen2.5:7b";
      inputGeminiKey.value = settings.gemini_api_key || "";
      selectVoice.value = settings.voice_pack || "Cute Girl";
      checkSafeMode.checked = settings.safe_mode !== false;
      
      updateActiveProviderLabel(settings.llm_provider, settings.ollama_model);
      toggleProviderRows();
    })
    .catch(err => console.error("Error loading settings:", err));
}

function updateActiveProviderLabel(provider, ollamaModel) {
  if (provider === "ollama") {
    activeProvider.innerText = `Ollama (${ollamaModel})`;
  } else if (provider === "mock") {
    activeProvider.innerText = "Offline Mode";
  } else {
    activeProvider.innerText = "Gemini API";
  }
}

// Toggle input field displays based on provider selection
function toggleProviderRows() {
  const provider = selectProvider.value;
  if (provider === "ollama") {
    rowOllama.classList.remove("hidden");
    rowGemini.classList.add("hidden");
  } else if (provider === "mock") {
    rowOllama.classList.add("hidden");
    rowGemini.classList.add("hidden");
  } else {
    rowOllama.classList.add("hidden");
    rowGemini.classList.remove("hidden");
  }
}

// Save Settings to Server
function saveSettings() {
  const settings = {
    llm_provider: selectProvider.value,
    ollama_model: inputOllamaModel.value,
    gemini_api_key: inputGeminiKey.value,
    voice_pack: selectVoice.value,
    safe_mode: checkSafeMode.checked
  };
  
  fetch("/api/settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings)
  })
    .then(res => res.json())
    .then(data => {
      addConsoleLog("Settings updated successfully.", "success");
      updateActiveProviderLabel(settings.llm_provider, settings.ollama_model);
      toggleProviderRows();
    })
    .catch(err => {
      addConsoleLog("Failed to save settings.", "error");
      console.error(err);
    });
}

// Speech to Text (Web Speech API) Setup
function setupSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    document.getElementById("btn-mic-input").style.display = "none";
    addConsoleLog("Web Speech API not supported in this browser.", "system");
    return;
  }
  
  recognition = new SpeechRecognition();
  recognition.continuous = false;
  recognition.interimResults = false;
  recognition.lang = "en-US";
  
  recognition.onstart = () => {
    isListening = true;
    document.getElementById("btn-mic-input").classList.add("listening");
    document.querySelector(".mic-ripple").classList.remove("hidden");
    addConsoleLog("Microphone listening... Speak now.", "system");
  };
  
  recognition.onresult = (event) => {
    const text = event.results[0][0].transcript;
    chatInput.value = text;
    addConsoleLog(`Speech recognized: "${text}"`, "success");
  };
  
  recognition.onerror = (event) => {
    console.error("Speech Recognition Error:", event.error);
    addConsoleLog(`Speech recognition error: ${event.error}`, "error");
    stopListening();
  };
  
  recognition.onend = () => {
    stopListening();
  };
}

function stopListening() {
  isListening = false;
  document.getElementById("btn-mic-input").classList.remove("listening");
  document.querySelector(".mic-ripple").classList.add("hidden");
  addConsoleLog("Microphone inactive.", "system");
}

function toggleListening() {
  if (!recognition) return;
  if (isListening) {
    recognition.stop();
  } else {
    recognition.start();
  }
}

// Event Listeners
btnSend.addEventListener("click", sendMessage);
chatInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") sendMessage();
});

document.getElementById("btn-clear-chat").addEventListener("click", () => {
  if (confirm("Are you sure you want to clear chat history?")) {
    fetch("/api/chat/clear", { method: "POST" })
      .then(() => {
        chatMessages.innerHTML = "";
        addConsoleLog("Chat history cleared.", "system");
      });
  }
});

document.getElementById("btn-clear-console").addEventListener("click", () => {
  consoleLogs.innerHTML = "";
});

selectProvider.addEventListener("change", toggleProviderRows);
btnSaveSettings.addEventListener("click", saveSettings);

document.getElementById("btn-voice-toggle").addEventListener("click", () => {
  isVoiceEnabled = !isVoiceEnabled;
  const onIcon = document.querySelector(".speaker-on-icon");
  const offIcon = document.querySelector(".speaker-off-icon");
  
  if (isVoiceEnabled) {
    onIcon.classList.remove("hidden");
    offIcon.classList.add("hidden");
    addConsoleLog("Voice Output enabled.", "system");
  } else {
    onIcon.classList.add("hidden");
    offIcon.classList.remove("hidden");
    addConsoleLog("Voice Output muted.", "system");
  }
});

document.getElementById("btn-mic-input").addEventListener("click", toggleListening);

// Initialization
window.addEventListener("DOMContentLoaded", () => {
  connectWebSocket();
  loadSettings();
  setupSpeechRecognition();
  
  // Initial stats fetch
  fetchStats();
  // Poll stats every 1.5 seconds
  setInterval(fetchStats, 1500);
});
