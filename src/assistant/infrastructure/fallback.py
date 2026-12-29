import os
import requests
from .groq_llm import GroqLLM

class FallbackLLM:
    """Groq when online, a local Ollama model otherwise."""
    def __init__(self):
        self.cloud = GroqLLM() if os.getenv("GROQ_API_KEY") else None

    def chat(self, messages, tools):
        if self.cloud and os.getenv("OFFLINE") != "1":
            from groq import APIConnectionError
            try:
                return self.cloud.chat(messages, tools)
            except APIConnectionError:
                pass
        import json
        body = {"model": os.getenv("LOCAL_MODEL", "qwen3:4b"), "messages": messages, "tools": tools}
        try:
            r = requests.post("http://localhost:11434/v1/chat/completions", json=body, timeout=120)
        except requests.ConnectionError:
            raise RuntimeError("No AI reachable. Add your Groq key in Settings and restart, or start Ollama.")
        r.raise_for_status()
        msg = r.json()["choices"][0]["message"]
        calls = [(c["id"], c["function"]["name"], json.loads(c["function"]["arguments"] or "{}"))
                 for c in msg.get("tool_calls") or []]
        return msg.get("content") or "", calls

    def _need_cloud(self):
        if not self.cloud:
            raise RuntimeError("Add your Groq API key in Settings, then restart.")
        return self.cloud

    def see(self, prompt, png):
        return self._need_cloud().see(prompt, png)

    def transcribe(self, path):
        return self._need_cloud().transcribe(path)
