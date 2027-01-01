import json
import mimetypes
import re
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent
GUI_DIR = ROOT / "gui"
HOST = "127.0.0.1"
PORT = 8787

sys.path.insert(0, str(ROOT))
from core.brain import Brain  # noqa: E402

BRAIN = None
BRAIN_LOCK = threading.Lock()


def split_response(text):
    raw = str(text or "")
    parts = re.split(r"\n\s*Fontes\s*:\s*", raw, maxsplit=1, flags=re.IGNORECASE)
    answer = parts[0].strip()
    sources = []

    if len(parts) > 1:
        current = None
        for line in parts[1].splitlines():
            item = line.strip()
            if not item:
                continue
            if item.startswith("- "):
                if current:
                    sources.append(current)
                current = {"title": item[2:].strip() or "Fonte", "url": ""}
                continue
            if current and not current.get("url") and (item.startswith("http://") or item.startswith("https://")):
                current["url"] = item
                continue
            if current and not current.get("url"):
                # URL line without scheme prefix or continuation; keep as URL/text fallback.
                current["url"] = item
                continue
            if item.startswith("http://") or item.startswith("https://"):
                sources.append({"title": item, "url": item})
        if current:
            sources.append(current)

    speak = re.sub(r"https?://\S+", "", answer)
    speak = re.sub(r"\s+", " ", speak).strip()
    return answer, speak, sources


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class Handler(BaseHTTPRequestHandler):
    server_version = "NEURA/1.0"

    def log_message(self, fmt, *args):
        return

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length > 0 else b""
        if not raw:
            return {}
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON object expected")
        return data

    def do_GET(self):
        if self.path == "/api/status":
            self._send_json(200, {"ok": True, "name": "NEURA", "status": "online"})
            return
        self._serve_static()

    def do_POST(self):
        if self.path.split("?", 1)[0] == "/api/chat":
            self._handle_chat()
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def _handle_chat(self):
        global BRAIN
        try:
            data = self._read_json()
        except Exception:
            self._send_json(400, {"ok": False, "error": "JSON inválido."})
            return

        message = data.get("message", "")
        if not isinstance(message, str) or not message.strip():
            self._send_json(400, {"ok": False, "error": "Mensagem vazia."})
            return

        if BRAIN is None:
            self._send_json(500, {"ok": False, "error": "Brain não inicializado."})
            return

        try:
            with BRAIN_LOCK:
                response = BRAIN.process(message)
        except Exception as e:
            self._send_json(500, {"ok": False, "error": str(e) or "Erro interno."})
            return

        text, speak_text, sources = split_response(response)
        self._send_json(
            200,
            {
                "ok": True,
                "text": text,
                "speak_text": speak_text,
                "sources": sources,
                "kind": "brain",
            },
        )

    def _serve_static(self):
        raw_path = unquote(self.path.split("?", 1)[0])
        path = raw_path
        if path == "/":
            path = "/index.html"

        rel = path.lstrip("/")
        target = (GUI_DIR / rel).resolve()
        root = GUI_DIR.resolve()
        try:
            target.relative_to(root)
        except ValueError:
            self._send_json(403, {"ok": False, "error": "Forbidden"})
            return

        if not target.is_file():
            self._send_json(404, {"ok": False, "error": "Not found"})
            return

        ctype = mimetypes.guess_type(str(target))[0]
        if not ctype:
            ext = target.suffix.lower()
            ctype = {
                ".html": "text/html; charset=utf-8",
                ".css": "text/css; charset=utf-8",
                ".js": "application/javascript; charset=utf-8",
                ".json": "application/json; charset=utf-8",
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".svg": "image/svg+xml",
                ".ico": "image/x-icon",
                ".webp": "image/webp",
                ".woff": "font/woff",
                ".woff2": "font/woff2",
            }.get(ext, "application/octet-stream")
        try:
            body = target.read_bytes()
        except Exception:
            self._send_json(500, {"ok": False, "error": "Erro ao ler ficheiro."})
            return

        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    global BRAIN
    BRAIN = Brain()

    server = Server((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}/"
    print(url)
    try:
        webbrowser.open(url)
    except Exception:
        pass

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        try:
            if BRAIN is not None:
                BRAIN.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
