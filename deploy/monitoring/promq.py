"""Мгновенный запрос к Prometheus API: python3 promq.py '<PromQL>'"""
import json, sys, urllib.parse, urllib.request
url = "http://127.0.0.1:9090/api/v1/query?" + urllib.parse.urlencode({"query": sys.argv[1]})
res = json.load(urllib.request.urlopen(url, timeout=5))["data"]["result"]
out = []
for x in res:
    lab = x["metric"].get("job") or x["metric"].get("alertname") or ""
    out.append((lab + "=" if lab else "") + format(float(x["value"][1]), ".2f"))
print(" ".join(out) or "нет данных")
