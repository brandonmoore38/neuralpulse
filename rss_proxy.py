#!/usr/bin/env python3
"""
NeuralPulse / CareCompass — Local CORS Proxy
Runs on http://localhost:8766 and forwards RSS feed requests.
No external dependencies — uses only Python standard library.

Usage:
    python3 rss_proxy.py          # starts on port 8766
    python3 rss_proxy.py 9000     # starts on custom port
"""

import sys
import urllib.request
import urllib.error
import socketserver
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8766


class ThreadedHTTPServer(socketserver.ThreadingMixIn, HTTPServer):
    """Handle each request in a separate thread — prevents slow feeds from blocking others."""
    daemon_threads = True


class CORSProxyHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self._send_cors(200)

    def do_GET(self):
        """Proxy the request to the target URL."""
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        target_url = params.get("url", [None])[0]
        if not target_url:
            self._send_cors(400)
            self._safe_write(b"Missing ?url= parameter")
            return

        try:
            req = urllib.request.Request(target_url, headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15",
                "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
            })
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
                content_type = resp.headers.get("Content-Type", "application/xml")

            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self._cors_headers()
            self.end_headers()
            self._safe_write(data)

        except urllib.error.HTTPError as e:
            self._send_cors(e.code)
            self._safe_write(f"Upstream error: {e.code} {e.reason}".encode())

        except urllib.error.URLError as e:
            self._send_cors(502)
            self._safe_write(f"Connection error: {str(e.reason)}".encode())

        except Exception as e:
            self._send_cors(502)
            self._safe_write(f"Proxy error: {str(e)}".encode())

    def _send_cors(self, code):
        """Send response with CORS headers."""
        self.send_response(code)
        self._cors_headers()
        self.end_headers()

    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _safe_write(self, data):
        """Write to response, ignoring BrokenPipeError (client disconnected)."""
        try:
            self.wfile.write(data)
        except BrokenPipeError:
            pass
        except ConnectionResetError:
            pass
        except Exception:
            pass

    def log_message(self, format, *args):
        """Compact logging — one line per request."""
        try:
            target = parse_qs(urlparse(self.path).query).get("url", ["?"])[0]
            short = target[:80] + "..." if len(target) > 80 else target
            status = args[1] if len(args) > 1 else "?"
            print(f"  [{status}] {short}")
        except Exception:
            pass

    def handle_one_request(self):
        """Override to catch BrokenPipeError at the request level."""
        try:
            super().handle_one_request()
        except BrokenPipeError:
            pass
        except ConnectionResetError:
            pass


def main():
    server = ThreadedHTTPServer(("127.0.0.1", PORT), CORSProxyHandler)
    print(f"""
╔══════════════════════════════════════════════════╗
║  RSS Proxy — running on http://localhost:{PORT}   ║
║  Threaded mode — handles parallel requests       ║
║  Press Ctrl+C to stop                            ║
╚══════════════════════════════════════════════════╝
""")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Proxy stopped.")
        server.server_close()


if __name__ == "__main__":
    main()
