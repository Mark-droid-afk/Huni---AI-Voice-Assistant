import base64, json, os
from groq import Groq

class GroqLLM:
    def __init__(self):
        self.client = Groq()

    def chat(self, messages, tools):
        from groq import BadRequestError
        def ask():
            return self.client.chat.completions.create(model=os.getenv("CHAT_MODEL", "openai/gpt-oss-120b"),
                messages=messages, tools=tools, temperature=0.2).choices[0].message
        try:
            msg = ask()
        except BadRequestError:  # the model sometimes writes a malformed tool call
            msg = ask()
        calls = [(c.id, c.function.name, json.loads(c.function.arguments or "{}")) for c in msg.tool_calls or []]
        return msg.content or "", calls

    def see(self, prompt, png):
        url = "data:image/png;base64," + base64.b64encode(png).decode()
        return self.client.chat.completions.create(
            model=os.getenv("VISION_MODEL", "qwen/qwen3.6-27b"),
            messages=[{"role": "user", "content": [{"type": "text", "text": prompt},
                      {"type": "image_url", "image_url": {"url": url}}]}]
        ).choices[0].message.content

    def transcribe(self, path):
        with open(path, "rb") as f:
            return self.client.audio.transcriptions.create(
                file=f, temperature=0, prompt="Taglish and English. Huni, remind me bukas, deadline, gastos, pesos.", model=os.getenv("STT_MODEL", "whisper-large-v3-turbo")).text
