Drop your key here as one line: `anthropic.txt` (Claude, used first) or `gemini.txt` (Gemini; optional `gemini_model.txt`, default `gemini-flash-latest`). Notepad (UTF-8) or PowerShell's `echo <key> > keys\anthropic.txt` (UTF-16) both read; with neither file, Jarvis speaks the engine's own lines and says `no key`.
The daily cap is `cap.json`: `{"calls_per_day": 80}` (80 when the file is absent); past it the engine's lines show, why `cap reached`.
Everything in this folder except this README is git-ignored, and the key is read per call, never logged or printed.

ANY AI (16 Nov): `ai.json`, used FIRST when present: any OpenAI-compatible chat API. One file, three fields:
  Gemini:      {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai", "model": "gemini-flash-latest", "key": "..."}
  OpenRouter:  {"base_url": "https://openrouter.ai/api/v1", "model": "qwen/qwen3.5-4b:free", "key": "..."}
  DeepSeek:    {"base_url": "https://api.deepseek.com/v1", "model": "deepseek-chat", "key": "..."}
  Local Ollama:{"base_url": "http://127.0.0.1:11434/v1", "model": "qwen3.5:4b", "key": ""}
Switch AI = edit this file (no restart: it is read on every call). A broken file -> the engine's lines, why "keys/ai.json unreadable".
Model names change with offers: copy the exact one from the provider's page.

THE SIGNAL READ (1 Dec, A548): `signal_ai.txt`, one line = the NAME of the saved AI (as 🔑 shows it) that writes the read at each signal. No file, or a name that is not saved: the active AI when it is a cloud one, else the first saved cloud AI. Never the phone or a local model. Read on every call.
