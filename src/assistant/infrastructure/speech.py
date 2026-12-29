import asyncio, os, tempfile
from functools import cached_property
import numpy as np, sounddevice as sd, soundfile as sf

RATE = 16000

class Speech:
    def __init__(self, llm):
        self.llm, self.offline = llm, os.getenv("OFFLINE") == "1"

    @cached_property
    def local_model(self):
        from faster_whisper import WhisperModel
        return WhisperModel("base", compute_type="int8")

    def listen(self, limit=20) -> str:
        chunks, quiet, spoke = [], 0, False
        with sd.InputStream(samplerate=RATE, channels=1, dtype="float32") as stream:
            noise = float(np.sqrt(np.mean(stream.read(4800)[0] ** 2)))
            while len(chunks) < limit * 10:
                chunk = stream.read(1600)[0]
                chunks.append(chunk)
                loud = float(np.sqrt(np.mean(chunk ** 2))) > max(noise * 3, 0.012)
                spoke, quiet = spoke or loud, 0 if loud else quiet + 1
                if quiet >= (12 if spoke else 60):
                    break
        if not spoke:
            return ""
        audio = np.concatenate(chunks)
        path = os.path.join(tempfile.gettempdir(), "assistant_in.wav")
        sf.write(path, audio, RATE)
        if self.offline:
            return " ".join(s.text for s in self.local_model.transcribe(path)[0]).strip()
        try:
            return self.llm.transcribe(path).strip()
        except Exception:
            return " ".join(s.text for s in self.local_model.transcribe(path)[0]).strip()

    def say(self, text: str):
        if not self.offline:
            try:
                return self._say_online(text)
            except Exception:
                pass
        if True:
            import pyttsx3
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
            return

    def _say_online(self, text):
        import edge_tts
        path = os.path.join(tempfile.gettempdir(), "assistant_out.mp3")
        asyncio.run(edge_tts.Communicate(text, os.getenv("VOICE", "fil-PH-BlessicaNeural")).save(path))
        sd.play(*sf.read(path))
        sd.wait()

    def wait_for_wake_word(self):
        import openwakeword
        from openwakeword.model import Model
        openwakeword.utils.download_models()
        model = Model(wakeword_models=["hey_jarvis"])
        with sd.InputStream(samplerate=RATE, channels=1, dtype="int16") as stream:
            while True:
                chunk, _ = stream.read(1280)
                if max(model.predict(np.squeeze(chunk)).values()) > 0.5:
                    return
