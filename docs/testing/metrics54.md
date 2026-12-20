# ЛР 54. Сбор системных и прикладных метрик

Дата прогона: 20.12.2026, учебная VM WSL2 Ubuntu 22.04. Комплект `monitor54-56` лежит в `deploy/monitoring/`.
Режим упрощённый: SSH-туннели не нужны, потому что порты VM на 127.0.0.1 доступны с Windows напрямую.

## Конфигурация

- Образы (теги зафиксированы в `.env`, файл остаётся на VM с правами 600): `prom/prometheus:v2.55.1`, `grafana/grafana:11.3.0`, `prom/alertmanager:v0.27.0`.
- exporter: `exporter.py --url https://cloudapp.test/status --ca /etc/cloud-application/pki/ca/ca.crt`, проверка TLS включена.
  Файл hosts на VM не правили. Обёртка `run_exporter.py` подменяет только разрешение имени cloudapp.test в IP eth0, а SNI и проверка сертификата остаются как есть.
- Prometheus (`prometheus.yml`): `scrape_interval: 15s`, две цели на одном exporter 127.0.0.1:9108,
  `job_name: system` → `/system` и `job_name: application` → `/application`.

## Targets

![Targets](../screenshots/lr54-b01-targets.png)
![Запрос CPU и lab_api_probe_success](../screenshots/lr54-b02-query.png)

## Таблица 2 – фактические измерения

| UTC | CPU, % | RAM, % | Диск, % | API 0/1 | Проба, мс |
|---|---|---|---|---|---|
| 08:57:15 | 1.27 | 15.52 | 0.56 | 1 | 4.49 |
| 08:57:35 | 1.43 | 15.45 | 0.56 | 1 | 3.21 |
| 08:57:55 | 1.46 | 15.60 | 0.56 | 1 | 4.26 |

В каждом замере `lab_api_http_status` = 200, а `up` = 1 у обеих целей.

## Вывод: up и доступность API

`up` говорит только о том, что Prometheus смог опросить exporter. Доступность самого API показывает `lab_api_probe_success`.
В ЛР 57 при остановленном app было `up{job="application"}=1`, `lab_api_probe_success=0` и `lab_api_http_status=502`.

## СРСП: метрики middleware

- `http_requests_total{method,route,status_class}` — счётчик, единица «запросы». RPS считается как `rate(...[1m])`.
- `http_requests_total{status_class="5xx"}`: доля 5xx = `sum(rate(5xx)) / sum(rate(all))`.
- `http_request_duration_seconds_bucket{route}` — гистограмма в секундах, нужна для p95.
- Ограничения. В метке route хранится шаблон маршрута (`/objects/{id}`), а не реальный путь. Пользователей, IP и токены в метки не пишем. Эндпоинт /metrics открыт только на loopback.
