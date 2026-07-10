Set WshShell = CreateObject("WScript.Shell")
' Run the FastAPI web backend server silently in the background
WshShell.Run "cmd /c cd /d ""d:\Projects\Bunny"" && .venv\Scripts\python.exe app.py", 0, False
' ' Run the background hands-free voice companion silently in the background
' WshShell.Run "cmd /c cd /d ""d:\Projects\Bunny"" && .venv\Scripts\python.exe run_voice_companion.py", 0, False
