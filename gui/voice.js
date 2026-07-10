let ws;
let isMicActive = false;
let isCameraActive = true;
let recognition;
let audioCtx;
let analyser;
let micStream;
let dataArray;
let canvas = document.getElementById("visualizer-canvas");
let ctx = canvas.getContext("2d");

// DOM Elements
const videoEl = document.getElementById("webcam-video");
const mascotContainer = document.getElementById("bunny-girl-avatar");
const mascotImg = document.getElementById("bunny-girl-img");
const emotionLabel = document.getElementById("avatar-emotion-label");
const subUserText = document.getElementById("sub-user-text");
const subBunnyText = document.getElementById("sub-bunny-text");

const btnToggleCamera = document.getElementById("btn-toggle-camera");
const btnToggleMic = document.getElementById("btn-toggle-mic");
const btnForcePrompt = document.getElementById("btn-force-prompt");

// Initialize Canvas Size
function resizeCanvas() {
  const rect = canvas.parentElement.getBoundingClientRect();
  canvas.width = rect.width;
  canvas.height = rect.height;
}
window.addEventListener("resize", resizeCanvas);
resizeCanvas();

// Webcam Controller
async function startWebcam() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 1280, height: 720 },
      audio: false
    });
    videoEl.srcObject = stream;
    isCameraActive = true;
    btnToggleCamera.classList.add("active-green");
    btnToggleCamera.classList.remove("active-red");
    videoEl.style.opacity = "0.15";
  } catch (err) {
    console.warn("Camera access denied or unavailable:", err);
    isCameraActive = false;
    btnToggleCamera.classList.remove("active-green");
    btnToggleCamera.classList.add("active-red");
  }
}

function stopWebcam() {
  if (videoEl.srcObject) {
    const tracks = videoEl.srcObject.getTracks();
    tracks.forEach(track => track.stop());
    videoEl.srcObject = null;
  }
  isCameraActive = false;
  btnToggleCamera.classList.remove("active-green");
  btnToggleCamera.classList.add("active-red");
  videoEl.style.opacity = "0";
}

// Chibi Image Emotion Morpher
function setEmotion(emotion) {
  // Clear classes
  mascotImg.className = "bunny-girl-img";
  mascotContainer.className = "bunny-girl-container";
  emotionLabel.className = "emotion-badge";

  switch(emotion) {
    case "listening":
      mascotImg.src = "/bunny_girl_listening.png";
      mascotImg.classList.add("emotion-listening");
      mascotContainer.classList.add("aura-listening");
      emotionLabel.innerText = "Listening";
      emotionLabel.classList.add("badge-listening");
      break;

    case "thinking":
      mascotImg.src = "/bunny_girl_thinking.png";
      mascotImg.classList.add("emotion-thinking");
      mascotContainer.classList.add("aura-thinking");
      emotionLabel.innerText = "Thinking";
      emotionLabel.classList.add("badge-thinking");
      break;

    case "speaking":
      mascotImg.src = "/bunny_girl_happy.png";
      mascotImg.classList.add("emotion-speaking");
      mascotContainer.classList.add("aura-speaking");
      emotionLabel.innerText = "Speaking";
      emotionLabel.classList.add("badge-speaking");
      break;

    case "happy":
      mascotImg.src = "/bunny_girl_happy.png";
      mascotImg.classList.add("emotion-happy");
      mascotContainer.classList.add("aura-happy");
      emotionLabel.innerText = "Happy";
      emotionLabel.classList.add("badge-happy");
      break;

    case "idle":
    default:
      mascotImg.src = "/bunny_girl.png";
      mascotImg.classList.add("emotion-idle");
      mascotContainer.classList.add("aura-idle");
      emotionLabel.innerText = "Idle";
      emotionLabel.classList.add("badge-idle");
      break;
  }
}

// Audio Analyzer Visualizer
async function initAudioAnalyzer() {
  if (audioCtx) return;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    micStream = stream;
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    analyser = audioCtx.createAnalyser();
    const source = audioCtx.createMediaStreamSource(stream);
    source.connect(analyser);
    analyser.fftSize = 64;
    const bufferLength = analyser.frequencyBinCount;
    dataArray = new Uint8Array(bufferLength);
    
    drawVisualizer();
  } catch (err) {
    console.warn("Could not access microphone for visualization:", err);
  }
}

function drawVisualizer() {
  requestAnimationFrame(drawVisualizer);
  if (!analyser) return;

  analyser.getByteFrequencyData(dataArray);

  ctx.clearRect(0, 0, canvas.width, canvas.height);

  const centerX = canvas.width / 2;
  const centerY = canvas.height / 2;
  const baseRadius = 110;
  
  // Calculate average volume peak
  let totalFreq = 0;
  for (let i = 0; i < dataArray.length; i++) {
    totalFreq += dataArray[i];
  }
  const avgVol = totalFreq / dataArray.length;

  // Sync scale/talking motion size with volume peak in real-time
  if (mascotImg.classList.contains("emotion-speaking")) {
    const scaleFactor = 1 + Math.min(0.08, avgVol / 300);
    mascotImg.style.transform = `scale(${scaleFactor})`;
  } else {
    mascotImg.style.transform = "scale(1)";
  }

  // Draw visualizer rings
  const barCount = 36;
  ctx.beginPath();
  for (let i = 0; i < barCount; i++) {
    const angle = (i * 2 * Math.PI) / barCount;
    const dataIndex = Math.floor((i / barCount) * dataArray.length);
    const amplitude = dataArray[dataIndex] || 0;
    
    // Scale visualizer magnitude based on volume
    const offset = (amplitude / 255) * 50;
    const r = baseRadius + offset;

    const x1 = centerX + Math.cos(angle) * baseRadius;
    const y1 = centerY + Math.sin(angle) * baseRadius;
    const x2 = centerX + Math.cos(angle) * r;
    const y2 = centerY + Math.sin(angle) * r;

    // Gradient matching current active emotion
    const grad = ctx.createLinearGradient(x1, y1, x2, y2);
    if (mascotImg.classList.contains("emotion-listening")) {
      grad.addColorStop(0, "rgba(0, 242, 254, 0.4)");
      grad.addColorStop(1, "rgba(0, 242, 254, 0.0)");
    } else if (mascotImg.classList.contains("emotion-thinking")) {
      grad.addColorStop(0, "rgba(255, 186, 8, 0.4)");
      grad.addColorStop(1, "rgba(255, 186, 8, 0.0)");
    } else if (mascotImg.classList.contains("emotion-speaking")) {
      grad.addColorStop(0, "rgba(255, 8, 68, 0.4)");
      grad.addColorStop(1, "rgba(255, 8, 68, 0.0)");
    } else {
      grad.addColorStop(0, "rgba(157, 78, 221, 0.2)");
      grad.addColorStop(1, "rgba(157, 78, 221, 0.0)");
    }

    ctx.strokeStyle = grad;
    ctx.lineWidth = 4;
    ctx.lineCap = "round";
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
  }
  ctx.stroke();
}

// Connect to Backend WebSocket
function connectWS() {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${protocol}//${window.location.host}/ws`;
  
  ws = new WebSocket(wsUrl);
  
  let pingInterval;
  
  ws.onopen = () => {
    console.log("Voice Mode websocket open.");
    pingInterval = setInterval(() => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "ping" }));
      }
    }, 10000);
  };
  
  ws.onclose = () => {
    if (pingInterval) clearInterval(pingInterval);
    setTimeout(connectWS, 3000);
  };
  
  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === "pong") return;
    
    if (data.type === "chat_response") {
      setEmotion("speaking");
      subBunnyText.innerText = `"${data.content}"`;
      
      // Calculate reading length to return to idle
      const wordCount = data.content.split(" ").length;
      const speakDurationMs = Math.max(3000, wordCount * 330);
      
      // Sentiment matching
      let targetEmotion = "idle";
      const lowerReply = data.content.toLowerCase();
      if (lowerReply.includes("error") || lowerReply.includes("fail")) {
        targetEmotion = "thinking"; // Sad/perplexed state
      } else if (lowerReply.includes("success") || lowerReply.includes("done") || lowerReply.includes("happy") || lowerReply.includes("welcome")) {
        targetEmotion = "happy";
      }

      setTimeout(() => {
        setEmotion(targetEmotion);
        if (targetEmotion === "happy") {
          setTimeout(() => setEmotion("idle"), 2500);
        }
      }, speakDurationMs);

    } else if (data.type === "tool_start") {
      setEmotion("thinking");
      subBunnyText.innerText = `[Action] Running ${data.name}...`;
    }
  };
}

// Speech Recognition STT Loop
function setupVoiceRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    subUserText.innerText = "Speech recognition not supported in this browser.";
    return;
  }

  recognition = new SpeechRecognition();
  recognition.continuous = true;
  recognition.interimResults = false;
  recognition.lang = "en-US";

  recognition.onstart = () => {
    isMicActive = true;
    btnToggleMic.className = "btn-circle active-green";
    setEmotion("listening");
    subUserText.innerText = "Listening... speak now.";
  };

  recognition.onresult = (event) => {
    const transcript = event.results[event.results.length - 1][0].transcript.trim();
    if (!transcript) return;

    subUserText.innerText = `You: "${transcript}"`;
    setEmotion("thinking");
    subBunnyText.innerText = "Processing...";

    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        type: "chat_message",
        content: transcript,
        voice: true
      }));
    }
  };

  recognition.onerror = (e) => {
    console.error("STT Error:", e);
    setEmotion("idle");
  };

  recognition.onend = () => {
    if (isMicActive) {
      // Loop continuous listening
      try {
        recognition.start();
      } catch (err) {}
    } else {
      setEmotion("idle");
      btnToggleMic.className = "btn-circle active-red";
      subUserText.innerText = "Microphone paused.";
    }
  };
}

// User Actions Handlers
btnToggleCamera.addEventListener("click", () => {
  if (isCameraActive) {
    stopWebcam();
  } else {
    startWebcam();
  }
});

btnToggleMic.addEventListener("click", () => {
  if (isMicActive) {
    isMicActive = false;
    if (recognition) recognition.stop();
  } else {
    initAudioAnalyzer();
    if (recognition) {
      isMicActive = true;
      try {
        recognition.start();
      } catch(err){}
    }
  }
});

btnForcePrompt.addEventListener("click", () => {
  const prompt = window.prompt("Type a command for Bunny:");
  if (prompt && prompt.trim()) {
    subUserText.innerText = `You (Typed): "${prompt.trim()}"`;
    setEmotion("thinking");
    subBunnyText.innerText = "Processing...";
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        type: "chat_message",
        content: prompt.trim(),
        voice: true
      }));
    }
  }
});

// Fetch settings and system diagnostics to populate Jarvis HUD
async function updateHUDStats() {
  try {
    const res = await fetch("/api/status");
    if (res.ok) {
      const stats = await res.json();
      const cpuVal = document.getElementById("hud-val-cpu");
      const ramVal = document.getElementById("hud-val-ram");
      const uptimeVal = document.getElementById("hud-val-uptime");
      
      if (cpuVal) cpuVal.innerText = `${stats.cpu}%`;
      if (ramVal) ramVal.innerText = `${stats.memory}%`;
      if (uptimeVal) uptimeVal.innerText = stats.uptime || "0h 0m";
    }
  } catch (err) {
    console.warn("Failed to fetch HUD stats:", err);
  }
}

async function loadHUDSettings() {
  try {
    const res = await fetch("/api/settings");
    if (res.ok) {
      const config = await res.json();
      const providerVal = document.getElementById("hud-val-provider");
      if (providerVal) providerVal.innerText = (config.llm_provider || "mock").toUpperCase();
    }
  } catch (err) {
    console.warn("Failed to load HUD settings:", err);
  }
}

// Initialization
window.addEventListener("DOMContentLoaded", () => {
  connectWS();
  setupVoiceRecognition();
  startWebcam();
  setEmotion("idle");
  loadHUDSettings();
  
  // HUD update timer
  setInterval(updateHUDStats, 1500);
  updateHUDStats();
  
  // Start microphone listening on launch by default
  setTimeout(() => {
    btnToggleMic.click();
  }, 1000);
});
