import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from offers import OfferLookupError, get_offer


HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", 8000))
INDEX_FILE = Path(__file__).with_name("index.html")


class OfferHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        request = urlparse(self.path)
        if request.path == "/":
            self._send(200, INDEX_FILE.read_bytes(), "text/html; charset=utf-8")
            return
        if request.path == "/api/offer":
            self._get_offer(request.query)
            return
        if request.path == "/callback":
            self._handle_callback(request.query)
            return
        self._send_json(404, {"error": "Página não encontrada."})

    def do_POST(self):
        request = urlparse(self.path)
        if request.path == "/callback":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8", errors="replace") if length > 0 else ""
            print(f"POST /callback recebido: query={request.query} body={body}", flush=True)
            self._send_json(200, {"status": "received"})
            return
        self._send_json(404, {"error": "Página não encontrada."})

    def _handle_callback(self, query):
        params = parse_qs(query)
        print(f"GET /callback recebido: {params}", flush=True)
        # Se for OAuth (ex: Mercado Livre), o código de autorização virá em params.get("code")
        self._send_json(200, {"status": "received", "params": params})

    def _get_offer(self, query):
        url = parse_qs(query).get("url", [""])[0]
        try:
            offer = get_offer(url)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        except OfferLookupError as error:
            self._send_json(502, {"error": str(error)})
            return
        self._send_json(200, offer)

    def _send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format_string, *args):
        print(f"{self.address_string()} - {format_string % args}", flush=True)


if __name__ == "__main__":
    print(f"Formatador de ofertas disponível em http://{HOST}:{PORT}", flush=True)
    ThreadingHTTPServer((HOST, PORT), OfferHandler).serve_forever()