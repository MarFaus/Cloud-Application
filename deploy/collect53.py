"""ЛР 53. Учебный сборщик журналов Compose в SQLite (только стандартная библиотека).

Запуск из каталога deploy: python3 collect53.py app db
Хранит только service, ts, level, event, status: исходные сообщения не сохраняются.
"""
import os, re, sqlite3, subprocess, sys
from pathlib import Path

os.umask(0o077)
home = Path.home() / ".cloudapp-lab53"
home.mkdir(mode=0o700, exist_ok=True)
db = home / "events.sqlite3"
sources = sys.argv[1:] or ["app", "db"]
stamp = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z$")
level_re = re.compile(
    r'\b(CRITICAL|ERROR|WARNING|WARN|'
    r'INFO|DEBUG|LOG|FATAL|PANIC)\b')
http_re = re.compile(r'HTTP/\d(?:\.\d)?"\s+([1-5]\d\d)\b')


def collect(service):
    cmd = ["sudo", "docker", "compose", "logs",
           "--since", "24h", "--tail", "100", "-t",
           "--no-color", "--no-log-prefix", service]
    result = subprocess.run(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True,
                            errors="replace", timeout=30)
    if result.returncode:
        raise RuntimeError("logs unavailable")
    for line in result.stdout.splitlines():
        ts, _, message = line.partition(" ")
        if not stamp.fullmatch(ts):
            continue
        m = level_re.search(message)
        level = m.group(1) if m else "UNKNOWN"
        status = http_re.search(message)
        event = "http" if status else "log"
        code = status.group(1) if status else ""
        yield (service, ts, level, event, code)


with sqlite3.connect(db) as con:
    con.execute("""CREATE TABLE IF NOT EXISTS events (
        service TEXT, ts TEXT, level TEXT, event TEXT, status TEXT,
        PRIMARY KEY (service, ts, level, event, status))""")
    for service in sources:
        try:
            rows = list(collect(service))
            old = con.total_changes
            con.executemany(
                "INSERT OR IGNORE INTO events VALUES (?, ?, ?, ?, ?)",
                rows)
            print(service, "read:", len(rows),
                  "new:", con.total_changes - old)
        except (RuntimeError, subprocess.TimeoutExpired, OSError):
            print(service, "BLOCKED: collection failed")
    print("Stored records by service:")
    for row in con.execute(
            "SELECT service, COUNT(*) FROM events GROUP BY service"):
        print(*row)
