"""Создаёт источник Prometheus и dashboard через API Grafana, экспортирует JSON без секретов.
Пароль admin читается из .env внутри VM и не печатается."""
import base64, json, re, urllib.request
pw = re.search(r"^GRAF_PASSWORD=(.*)$", open("/opt/monitor54-56/.env").read(), re.M).group(1).strip()
AUTH = "Basic " + base64.b64encode(f"admin:{pw}".encode()).decode()
G = "http://127.0.0.1:3000"
def api(method, path, body=None):
    req = urllib.request.Request(G + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": AUTH, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r: return r.status, json.load(r)
    except urllib.error.HTTPError as e: return e.code, json.load(e)
st, ds = api("GET", "/api/datasources/name/Prometheus")
if st == 404:
    st, ds = api("POST", "/api/datasources", {"name": "Prometheus", "type": "prometheus", "url": "http://127.0.0.1:9090",
                                              "access": "proxy", "isDefault": True})
    ds = ds["datasource"]
print("datasource:", st, ds["name"], ds["type"], ds["url"], "uid=" + ds["uid"])
st, h = api("GET", f"/api/datasources/uid/{ds['uid']}/health")
print("datasource health:", st, h.get("status"), h.get("message"))
src = {"type": "prometheus", "uid": ds["uid"]}
def ts(title, targets, unit, x, y, w=12, h=8, kind="timeseries", extra=None):
    p = {"type": kind, "title": title, "datasource": src, "gridPos": {"x": x, "y": y, "w": w, "h": h},
         "targets": [{"refId": chr(65+i), "expr": e, "legendFormat": l, "datasource": src, "editorMode": "code"}
                     for i, (e, l) in enumerate(targets)],
         "fieldConfig": {"defaults": {"unit": unit}, "overrides": []}}
    if extra: p["fieldConfig"]["defaults"].update(extra.get("defaults", {})); p["options"] = extra.get("options", {})
    return p
panels = [
  ts("CPU, %", [("100*(1-rate(lab_cpu_idle_ticks_total[1m])/rate(lab_cpu_total_ticks_total[1m]))", "CPU")], "percent", 0, 0,
     extra={"defaults": {"min": 0, "max": 100}}),
  ts("Память и диск, %", [("100*lab_memory_used_ratio", "RAM"), ("100*lab_disk_used_ratio", "Диск /")], "percent", 12, 0,
     extra={"defaults": {"min": 0, "max": 100}}),
  ts("Доступность API", [("lab_api_probe_success", "API")], "none", 0, 8, w=6, kind="stat",
     extra={"defaults": {"noValue": "No data", "mappings": [{"type": "value", "options": {"0": {"text": "0 недоступен", "color": "red"},
            "1": {"text": "1 доступен", "color": "green"}}}],
            "thresholds": {"mode": "absolute", "steps": [{"color": "red", "value": None}, {"color": "green", "value": 1}]}},
            "options": {"reduceOptions": {"calcs": ["lastNotNull"]}, "colorMode": "background"}}),
  ts("Время пробы, ms", [("1000*lab_api_probe_duration_seconds", "проба")], "ms", 6, 8, w=12),
  ts("Актуальность источников (up)", [('up{job=~"system|application"}', "{{job}}")], "none", 18, 8, w=6, kind="stat",
     extra={"defaults": {"noValue": "No data", "thresholds": {"mode": "absolute", "steps": [{"color": "red", "value": None}, {"color": "green", "value": 1}]}},
            "options": {"reduceOptions": {"calcs": ["lastNotNull"]}, "colorMode": "background"}}),
]
dash = {"uid": "cloudapp-lab55", "title": "Cloud Application – учебный стенд", "time": {"from": "now-5m", "to": "now"},
        "refresh": "15s", "timezone": "utc", "panels": panels, "schemaVersion": 39}
st, r = api("POST", "/api/dashboards/db", {"dashboard": dash, "overwrite": True})
print("dashboard save:", st, r.get("status"), r.get("url"), "version", r.get("version"))
st, full = api("GET", "/api/dashboards/uid/cloudapp-lab55")
exp = full["dashboard"]; exp.pop("id", None)
s = json.dumps(exp, ensure_ascii=False, indent=2)
assert pw not in s
open("/tmp/dashboard55.json", "w").write(s)
print("export:", len(s), "байт, панелей", len(exp["panels"]), "пароль в экспорте: нет")
