"""Local notification sink; accepts only small requests on loopback."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/notify":
            self.send_error(404); return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=65536: raise ValueError()
            data=json.loads(self.rfile.read(n))
            for alert in data.get("alerts",[]):
                print(alert.get("status"),alert.get("labels",{}).get("alertname"),flush=True)
        except (ValueError,TypeError,AttributeError):
            self.send_error(400); return
        self.send_response(200); self.end_headers()
HTTPServer(("127.0.0.1",9199),Receiver).serve_forever()
