"""Local lab exporter, Python 3. No dependencies."""
import argparse, os, shutil, ssl, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import build_opener, HTTPSHandler, HTTPRedirectHandler
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError

p = argparse.ArgumentParser()
p.add_argument("--url", required=True)
p.add_argument("--ca", required=True)
a = p.parse_args()
if urlsplit(a.url).scheme != "https":
    p.error("--url must use HTTPS")
ctx = ssl.create_default_context(cafile=a.ca)

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

opener = build_opener(HTTPSHandler(context=ctx), NoRedirect())

def system_metrics():
    with open("/proc/stat") as f:
        cpu = list(map(int, f.readline().split()[1:9]))
    total, idle = sum(cpu), cpu[3] + cpu[4]
    with open("/proc/meminfo") as f:
        mem = {r.split(":")[0]: int(r.split()[1])*1024
               for r in f if r.split(":")[0] in ("MemTotal","MemAvailable")}
    disk = shutil.disk_usage("/")
    return {"lab_cpu_total_ticks_total":total, "lab_cpu_idle_ticks_total":idle,
            "lab_memory_used_ratio":1-mem["MemAvailable"]/mem["MemTotal"],
            "lab_disk_used_ratio":disk.used/disk.total}

def application_metrics():
    start = time.monotonic()
    status = 0
    try:
        with opener.open(a.url, timeout=3) as r:
            status = r.status
    except HTTPError as e:
        status = e.code
        e.close()
    except (URLError, TimeoutError, OSError):
        pass
    return {"lab_api_probe_success": int(status==200),
            "lab_api_http_status": status,
            "lab_api_probe_duration_seconds": time.monotonic()-start}

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/system", "/application"):
            self.send_error(404); return
        records = system_metrics() if self.path == "/system" else application_metrics()
        body = "".join(f"{k} {v}\n" for k,v in records.items()).encode()
        self.send_response(200)
        self.send_header("Content-Type","text/plain; version=0.0.4")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self,*args):
        pass

HTTPServer(("127.0.0.1",9108),Handler).serve_forever()
