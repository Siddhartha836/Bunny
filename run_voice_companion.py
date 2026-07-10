import io
import os
import sys
import wave
import json
import time
import sounddevice as sd
import numpy as np
import speech_recognition as sr

# Add project root to sys path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from llm.brain import generate_response, load_settings
from voice.tts import speak_text
from database.db import add_chat_msg, get_chat_history

def play_beep(freq=880, duration=0.12, volume=0.25):
    """Generates a clean acoustic beep using sounddevice (no external audio files needed)."""
    try:
        fs = 16000
        t = np.linspace(0, duration, int(fs * duration), endpoint=False)
        wave_data = volume * np.sin(2 * np.pi * freq * t)
        # Fade out to prevent click artifact
        fade = np.linspace(1, 0, len(wave_data))
        wave_data = wave_data * fade
        sd.play(wave_data, fs)
        sd.wait()
    except Exception:
        pass

def play_double_beep():
    play_beep(880, 0.08)
    time.sleep(0.04)
    play_beep(1046, 0.1)

def play_done_beep():
    play_beep(587, 0.12)

def record_audio(duration=2.5, fs=44100) -> bytes:
    """Records audio from default system microphone using sounddevice."""
    recording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
    sd.wait()
    return recording.tobytes()

def transcribe_audio(audio_bytes, fs_source=44100, fs_target=16000) -> str:
    """Applies volume normalization, downsamples to 16000 Hz, and transcribes to text."""
    try:
        recording_flat = np.frombuffer(audio_bytes, dtype='int16')
        if len(recording_flat) == 0:
            return ""
            
        max_val = np.max(np.abs(recording_flat))
        
        # Apply Software Gain Boost / Normalization
        if max_val > 20:
            boost_factor = 26000.0 / max_val
            recording_flat = np.clip(recording_flat * boost_factor, -32768, 32767).astype('int16')
            
        # Resample using linear interpolation
        num_samples = int(len(recording_flat) * fs_target / fs_source)
        resampled = np.interp(
            np.linspace(0, len(recording_flat), num_samples, endpoint=False),
            np.arange(len(recording_flat)),
            recording_flat
        ).astype('int16')
        
        # Save to memory WAV
        wav_io = io.BytesIO()
        with wave.open(wav_io, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(fs_target)
            wf.writeframes(resampled.tobytes())
            
        wav_io.seek(0)
        
        r = sr.Recognizer()
        with sr.AudioFile(wav_io) as source:
            audio = r.record(source)
            
        return r.recognize_google(audio).strip()
    except sr.UnknownValueError:
        return "" # Silence/unrecognized
    except Exception as e:
        print(f"[!] Transcription error: {str(e)}")
        return ""

def main():
    print("==================================================")
    print("BUNNY BACKGROUND VOICE COMPANION ACTIVE")
    print("==================================================")
    print("[*] Listening for wake word 'Bunny'...")
    
    fs = 44100
    r = sr.Recognizer()
    
    while True:
        try:
            # 1. Continuous wake-word monitoring (2.5s window)
            audio_bytes = record_audio(duration=2.5, fs=fs)
            text = transcribe_audio(audio_bytes, fs_source=fs)
            
            # Print whatever is heard for real-time debugging
            if text:
                print(f"[Heard]: '{text}'")
                
            # Match phonetically similar wake words
            wake_words = ["bunny", "funny", "honey", "money", "bonny", "body", "ponny"]
            matched_wake = None
            for word in wake_words:
                if text and word in text.lower():
                    matched_wake = word
                    break
                    
            if matched_wake:
                print(f"\n[+] Wake Word Detected ('{matched_wake}'): '{text}'")
                play_double_beep()
                print("[*] Recording command... speak now...")
                
                # 2. Record command (5.5s window)
                cmd_bytes = record_audio(duration=5.5, fs=fs)
                play_done_beep()
                print("[*] Transcribing command...")
                
                command = transcribe_audio(cmd_bytes, fs_source=fs)
                if not command:
                    print("[-] No command recognized.")
                    continue
                    
                print(f"[Voice Command]: '{command}'")
                
                # 3. Save User message to SQLite history
                add_chat_msg("user", command)
                
                # 4. Fetch recent history and format for LLM brain
                raw_history = get_chat_history(limit=15)
                history = []
                for msg in raw_history[:-1]: # Exclude the command we just added so it's passed as user_prompt
                    role_map = {"user": "user", "bunny": "model"}
                    ui_role = role_map.get(msg["role"], "user")
                    history.append({
                        "role": ui_role,
                        "parts": [{"text": msg["content"]}]
                    })
                
                # 5. Generate response using Gemini/LLM
                print("[*] Brain processing response...")
                settings = load_settings()
                
                # Define callback to print tool executions
                def console_tool_callback(func_name, func_args):
                    print(f"    [TOOL CALL] Executing: {func_name} with args {func_args}")
                
                try:
                    reply, _ = generate_response(
                        command,
                        history,
                        console_tool_callback
                    )
                except Exception as e:
                    reply = f"Error processing command: {str(e)}"
                
                print(f"[Bunny Response]: '{reply}'")
                
                # 6. Save Bunny response to database
                add_chat_msg("bunny", reply)
                
                # 7. Speak response
                voice_pack = settings.get("voice_pack", "Cute Girl")
                speak_text(reply, voice_pack)
                
                print("\n[*] Listening for wake word 'Bunny'...")
                
        except KeyboardInterrupt:
            print("\n[-] Voice companion stopped.")
            break
        except Exception as e:
            print(f"[!] Error in loop: {str(e)}")
            time.sleep(2)

if __name__ == "__main__":
    main()
