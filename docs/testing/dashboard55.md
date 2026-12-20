# ЛР 55. Панель Grafana

Дата прогона: 20.12.2026. Grafana 11.3.0 слушает 127.0.0.1:3000. Вход только под admin: регистрация и анонимный доступ выключены, запрос без входа получает 401.
Источник данных Prometheus `http://127.0.0.1:9090`, проверка источника вернула «Successfully queried the Prometheus API».
Источник и dashboard созданы через HTTP API Grafana скриптом `deploy/monitoring/dash55.py`. Пароль скрипт берёт из `.env` на VM и нигде не печатает.

Dashboard «Cloud Application – учебный стенд»: диапазон Last 5 minutes (UTC), автообновление 15s.
Экспорт без секретов лежит в [dashboard55.json](dashboard55.json).

| Панель | PromQL | Вид |
|---|---|---|
| CPU, % | `100*(1-rate(lab_cpu_idle_ticks_total[1m])/rate(lab_cpu_total_ticks_total[1m]))` | Time series, percent 0–100 |
| Память и диск, % | `100*lab_memory_used_ratio`, `100*lab_disk_used_ratio` | Time series, две серии |
| Доступность API | `lab_api_probe_success` | Stat, Last (not null), при отсутствии данных No data, 0 красный, 1 зелёный |
| Время пробы, ms | `1000*lab_api_probe_duration_seconds` | Time series, ms |
| Актуальность источников | `up{job=~"system\|application"}` | Stat (дополнительная панель) |

![Dashboard](../screenshots/lr55-b01-dashboard.png)

## Таблица 2 – проверка визуализации (09:00:12 UTC, диапазон 08:55–09:00)

| Панель | Значение в Prometheus | Соответствует источнику? |
|---|---|---|
| CPU | 1.17 % | да, линия около 1 % |
| Память и диск | RAM 16.43 %, диск 0.57 % | да |
| API | 1 | да, «1 доступен». Клиентский GET /status = 200 |
| Длительность | 3.63 ms | да, значения в диапазоне 3–6 ms |

Не сделано из полного варианта: пороговые цвета для CPU и памяти, сохранение дашборда через UI.
