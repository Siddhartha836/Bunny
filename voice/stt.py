# Speech to Text stub module
# Real-time voice recognition is also performed via the HTML5 Web Speech API in the browser.

def listen_mic() -> str:
    """Listens to the microphone and returns recognized text.
    Fallback to browser-side SpeechRecognition if packages are missing.
    """
    try:
        import speech_recognition as sr
        r = sr.Recognizer()
        with sr.Microphone() as source:
            print("Listening...")
            r.adjust_for_ambient_noise(source)
            audio = r.listen(source, timeout=5, phrase_time_limit=10)
        try:
            text = r.recognize_google(audio)
            return text
        except sr.UnknownValueError:
            return "Error: Could not understand audio"
        except sr.RequestError as e:
            return f"Error: Speech recognition request failed; {e}"
    except ImportError:
        return "Error: SpeechRecognition or PyAudio not installed. Using web-mic fallback."
    except Exception as e:
        return f"Error listening: {str(e)}"
