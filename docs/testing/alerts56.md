# ЛР 56. Правила и уведомления

Дата прогона: 20.12.2026. Правила из `rules-lab56.yml` скопированы в `rules.yml`, исходный файл сохранён как `rules-before56.yml`. Проверка `promtool check rules` прошла: SUCCESS, 2 rules.

| Правило | Выражение | for |
|---|---|---|
| LabApiUnavailable | `lab_api_probe_success == 0` | 30s (учебный порог) |
| LabScrapeUnavailable | `up{job=~"system\|application"} == 0` | 30s |

Канал: Alertmanager 127.0.0.1:9093 (`group_wait 5s`, `send_resolved: true`) → webhook на `receiver.py` 127.0.0.1:9199/notify. Реальным адресатам ничего не отправляется.

## Таблица 2 – протокол (отказ: остановка exporter)

| Этап | UTC | Наблюдение |
|---|---|---|
| Остановка exporter | 09:02:06 | процессу отправлен SIGINT, как при Ctrl+C |
| Pending | 09:02:22 | up=0 для system и application |
| Firing | 09:02:47 | Prometheus: firing |
| Уведомление | 09:02:52 | receiver: `firing LabScrapeUnavailable` ×2 (обе цели) |
| Возобновление exporter | 09:03:08 | та же команда, URL и CA прежние |
| Resolved | 09:03:22 | receiver: `resolved LabScrapeUnavailable` ×2 |

От остановки до уведомления прошло 46 с: опрос раз в 15 с, for 30 с, group_wait 5 с. От возобновления до resolved — 14 с.
LabApiUnavailable в этом опыте не сработало: без exporter метрики `lab_api_probe_success` нет вовсе, а отсутствие ряда не равно нулю.
Второе правило проверено в ЛР 57 на настоящем отказе app: firing в 09:05:01, resolved в 09:06:01.

![Prometheus Alerts](../screenshots/lr56-b01-prom-firing.png)
![Alertmanager](../screenshots/lr56-b02-am-firing.png)
![Разрыв на панели Grafana](../screenshots/lr56-b03-grafana-gap.png)

Время в строке HTTP-журнала receiver (14:02) — локальный пояс VM, UTC+5.

## СРСП: правило по диску

`lab_disk_used_ratio > 0.85` с `for: 10m`. Диск заполняется медленно, поэтому короткие всплески не важны, а 10 минут исключают ложные срабатывания при ротации журналов.
Проверить правило без нагрузки можно через `promtool test rules` с синтетическим рядом или временным порогом 0.001.

Не сделано: проверка LabApiUnavailable с заведомо отсутствующим маршрутом. Вместо неё правило проверено на отказе app в ЛР 57.
