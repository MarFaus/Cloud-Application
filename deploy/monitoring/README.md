# Мониторинг (ЛР 54–57)

Комплект `monitor54-56` (Prometheus, Grafana, Alertmanager на 127.0.0.1) и учебные скрипты к нему.

```bash
cp -n .env.example .env && chmod 600 .env   # теги образов и пароль Grafana задаются только на сервере
docker compose -p cloudapp-mon up -d --no-build --pull never prometheus grafana alertmanager
python3 run_exporter.py <IP VM> --url https://cloudapp.test/status --ca /etc/cloud-application/pki/ca/ca.crt
python3 receiver.py
python3 dash55.py          # источник Prometheus + dashboard через API Grafana
python3 promq.py 'up'      # мгновенный запрос к Prometheus
```

`rules.yml` — правила ЛР 56 (копия `rules-lab56.yml`). Результаты лежат в `docs/testing/metrics54.md`, `dashboard55.md`, `alerts56.md`, `incident57.md`, скриншоты — в `docs/screenshots/`.
