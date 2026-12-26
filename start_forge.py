"""Starts Forge Console on http://localhost:8000.

- Serves the page, so Ollama and the webcam work without extra setup.
- Checks that Ollama is running.
- Optional natural voice: if the 'piper-tts' package is installed, it downloads a British
  male voice once (about 60 MB) and speaks with it, fully offline. Without Piper the page
  falls back to your browser's built-in voices.

Setup for the natural voice:   pip install piper-tts
Needs Python 3. Stop with Ctrl+C.
"""
import http.server
import io
import json
import os
import re
import socketserver
import threading
import urllib.parse
import urllib.request
import wave

PORT = 8000
PAGE = "Forge Console.html"
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)

VOICE_NAME = "en_GB-alan-medium"
VOICE_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/"
VOICE_DIR = os.path.join(HERE, "voices")
voice = None
voice_lock = threading.Lock()


def check_ollama():
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=3) as r:
            names = [m["name"] for m in json.load(r).get("models", [])]
    except Exception:
        print("Ollama is not reachable. Install it from ollama.com, start it, then run:")
        print("    ollama pull llama3.1")
        return
    if names:
        print("Ollama is running. Models found:", ", ".join(names))
    else:
        print("Ollama is running but has no models. Run:  ollama pull llama3.1")


def load_voice():
    global voice
    try:
        from piper import PiperVoice
    except ImportError:
        print("Natural voice is off. To turn it on, run:  pip install piper-tts   then start this again.")
        return
    os.makedirs(VOICE_DIR, exist_ok=True)
    for ext in (".onnx", ".onnx.json"):
        path = os.path.join(VOICE_DIR, VOICE_NAME + ext)
        if os.path.exists(path):
            continue
        print("Downloading voice file", VOICE_NAME + ext, "(one time only)...")
        try:
            urllib.request.urlretrieve(VOICE_URL + VOICE_NAME + ext, path + ".part")
            os.replace(path + ".part", path)
        except Exception as err:
            print("Could not download the voice:", err)
            return
    try:
        voice = PiperVoice.load(os.path.join(VOICE_DIR, VOICE_NAME + ".onnx"))
        print("Natural voice ready:", VOICE_NAME)
    except Exception as err:
        print("Could not load the voice:", err)


# Tuned from a measurement of the reference clip: about 0.45 s of silence between sentences,
# statements that fall in pitch at the end, and most energy below roughly 1.2 kHz (a warm,
# slightly dark tone). WARMTH blends in a gentle low-pass; set it to 0 to switch that off.
SENTENCE_GAP = 0.45
WARMTH = 0.3


def synth_one(text):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        if hasattr(voice, "synthesize_wav"):
            voice.synthesize_wav(text, wav)
        else:
            voice.synthesize(text, wav)
    return buf.getvalue()


def warm(pcm, params):
    if WARMTH <= 0 or params.sampwidth != 2:
        return pcm
    try:
        import numpy as np
    except ImportError:
        return pcm
    x = np.frombuffer(pcm, dtype=np.int16).astype(np.float32)
    a = 1.0 - float(np.exp(-2.0 * np.pi * 3500.0 / params.framerate))
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a * (float(x[i]) - acc)
        y[i] = acc
    mixed = x * (1.0 - WARMTH) + y * WARMTH
    return np.clip(mixed, -32768, 32767).astype(np.int16).tobytes()


def synthesize(text):
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()] or [text]
    chunks, params = [], None
    for part in parts:
        with wave.open(io.BytesIO(synth_one(part)), "rb") as w:
            params = w.getparams()
            chunks.append(w.readframes(w.getnframes()))
    gap = b"\x00" * (int(params.framerate * SENTENCE_GAP) * params.sampwidth * params.nchannels)
    pcm = warm(gap.join(chunks), params)
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(params.nchannels)
        w.setsampwidth(params.sampwidth)
        w.setframerate(params.framerate)
        w.writeframes(pcm)
    return out.getvalue()


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/tts_status":
            self.reply(200, json.dumps({"ok": voice is not None}).encode(), "application/json")
        else:
            super().do_GET()

    def do_POST(self):
        if self.path != "/tts" or voice is None:
            self.reply(404, b"", "text/plain")
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            text = str(json.loads(self.rfile.read(size)).get("text", ""))[:500]
            with voice_lock:
                audio = synthesize(text)
        except Exception:
            self.reply(500, b"", "text/plain")
            return
        self.reply(200, audio, "audio/wav")


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


check_ollama()
load_voice()
url = f"http://localhost:{PORT}/{urllib.parse.quote(PAGE)}"
with Server(("127.0.0.1", PORT), Handler) as server:
    print("Forge Console is at", url)
    print("Press Ctrl+C to stop.")
    import webbrowser
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")