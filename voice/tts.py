import asyncio
import os
import edge_tts
import subprocess
import time
import sys

VOICE_MAPs = {
    "Cute Girl": "en-US-JennyNeural",
    "Calm Girl": "en-US-AriaNeural",
    "Anime Girl": "ja-JP-NanamiNeural",
    "Young Boy": "en-US-AnaNeural",
    "Deep Voice": "en-US-GuyNeural",
    "Robot": "en-US-SteffanNeural"
}

# Temporary audio path inside workspace logs directory
AUDIO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
AUDIO_FILE = os.path.abspath(os.path.join(AUDIO_DIR, "tts_output.mp3"))

def play_mp3_powershell(path: str):
    """Plays an MP3 file using Windows Media Player COM object via PowerShell."""
    if not os.path.exists(path):
        return
        
    # Escape path backslashes for PowerShell double-quoted string
    escaped_path = path.replace("\\", "\\\\")
    
    ps_command = f"""
    $player = New-Object -ComObject WMPLib.WindowsMediaPlayer;
    $player.URL = "{escaped_path}";
    while ($player.playState -eq 0 -or $player.playState -eq 9 -or $player.playState -eq 10) {{
        Start-Sleep -Milliseconds 50
    }}
    while ($player.playState -eq 3 -or $player.playState -eq 6) {{
        Start-Sleep -Milliseconds 100
    }}
    $player.close()
    """
    try:
        subprocess.run(
            ["powershell", "-Command", ps_command],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
        )
    except Exception as e:
        print(f"PowerShell playback failed: {str(e)}")

async def speak_text_async(text: str, voice_pack: str = "Cute Girl"):
    """Synthesizes text to speech using edge-tts and plays it using PowerShell."""
    voice = VOICE_MAPs.get(voice_pack, "en-US-JennyNeural")
    
    os.makedirs(AUDIO_DIR, exist_ok=True)
    
    # Generate MP3
    try:
        # Delete old output file if exists to prevent lock issues
        if os.path.exists(AUDIO_FILE):
            try:
                os.remove(AUDIO_FILE)
            except Exception:
                pass
                
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(AUDIO_FILE)
    except Exception as e:
        print(f"Error generating TTS: {str(e)}")
        return False
        
    # Play MP3
    try:
        # Run play command blocking/sync
        play_mp3_powershell(AUDIO_FILE)
        return True
    except Exception as e:
        print(f"TTS playback failed: {str(e)}")
        return False

def speak_text(text: str, voice_pack: str = "Cute Girl"):
    """Synchronous entry point for speaking text."""
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(speak_text_async(text, voice_pack))
        loop.close()
    except Exception as e:
        print(f"TTS run failed: {str(e)}")
