# Анализ журналов Cloud Application (ЛР 52)

| Параметр | Значение |
| --- | --- |
| Дата и время | 17.12.2026, 12:05–12:07 UTC |
| Версия | Cloud Application 0.8, коммит cd8f1d1 (release/0.8) |
| Компоненты | app (uvicorn), db (PostgreSQL 16.16), notification, Nginx (журнал `cloudapp.access.log`, вне Compose) |
| Сервисы Compose | db, migrate (Exited 0, разовая миграция), notification, app |
| Интервал | `--since 10m` от 12:06:21 UTC; для db дополнительно `--since 168h` |
| Фильтры | `grep -E "(/status\|/auth/me)"`, `grep -v 127.0.0.1`, `grep -Ei "warning\|error\|critical\|timeout"` |

Адреса клиентов в приведённых строках заменены на `<адрес>`. Токенов, паролей и строк подключения
в выдержках нет.

## Формат журналов

- **app** и **notification**: текстовый журнал доступа uvicorn `INFO: адрес - "МЕТОД путь HTTP/1.1" код`.
  Своего времени в строке нет, его добавляет `docker compose logs -t` (UTC, наносекунды). Есть уровень,
  метод, путь и код. Поля события и `request_id` нет.
- **db**: `время UTC [pid] УРОВЕНЬ: сообщение` (уровни PostgreSQL LOG, FATAL, ERROR).
- **Nginx**: формат combined: время в UTC+5, путь, код, размер ответа, User-Agent.
- Каждые 5 с приходят записи healthcheck `GET /status` с 127.0.0.1: 118 из 149 строк app за 10 минут.

## Реальные наблюдения

Запросы с клиента (время клиента UTC): 12:06:17.608 перед `/status`, 12:06:17.708 перед
`/auth/me`, 12:06:17.792 после. Ответы: 200 и 404.

| Источник / время (UTC) | Событие и уровень | Интерпретация / доказательство |
| --- | --- | --- |
| app 12:06:17.907 | INFO `"GET /status HTTP/1.1" 200 OK` | Штатный запрос, ответ 200. Совпадает с запросом клиента по пути, коду и порядку. Время в журнале на 0,1–0,3 с позже клиентского: часы Windows и VM расходятся, точная корреляция не гарантирована |
| app 12:06:17.994 | INFO `"GET /auth/me HTTP/1.1" 404 Not Found` | Маршрута нет (аутентификации в 0.8 нет, DEF-001). Уровень INFO: для uvicorn это нормальный ответ. В интервале ещё четыре таких же запроса от ЛР 51 (12:00:19 и 12:03:13–14), поэтому наш выделен по времени и User-Agent `curl/8.23.0` в Nginx |
| Nginx 17:06:17 +0500 | `GET /status` 200 263, `GET /auth/me` 404 22, `curl/8.23.0` | Те же два запроса на входе. Из последних 400 строк: 378 ответов 200 и 5 ответов 404 |
| app, notification, db за 10 мин | нет совпадений по warning, error, critical, timeout | В этом интервале предупреждений и ошибок нет. «Не найдено» не значит «не было»: уровни ниже INFO не пишутся, а uvicorn не журналирует длительность |
| db 11:23:59 | FATAL `role "-d" does not exist` | Ошибка подключения: в ЛР 45 команда psql, переданная через `wsl bash -c`, потеряла кавычки, и `-d` ушёл как имя роли. Подтверждено временем и историей работы |
| db 7 раз за неделю | FATAL `terminating connection due to administrator command` | Сессии закрываются при остановке контейнера (последняя в 11:24:35, затем в 11:24:45 «starting PostgreSQL»). Это штатная остановка WSL, а не сбой |
| db 11:29:53–11:34:24 | LOG `checkpoint ... total=270.554 s` | Плановая контрольная точка (`checkpoint starting: time`), растянута на 4,5 минуты настройкой `checkpoint_completion_target`. Не ошибка |

## Учебный пример (данные методички, не Cloud Application)

Хронология r-102:

| Время | Сервис | Уровень | Событие |
| --- | --- | --- | --- |
| 10:00:01.000 | app | INFO | notification_requested |
| 10:00:01.040 | notification | INFO | request_received |
| 10:00:03.030 | app | WARNING | upstream_timeout |
| 10:00:03.040 | app | ERROR | request_completed: 504 |
| 10:00:03.300 | notification | INFO | notification_accepted |

| Показатель | Результат |
| --- | --- |
| Длительность до HTTP 504 | 03.040 − 01.000 = 2040 мс (r-101 целиком: 280 − 100 = 180 мс) |
| Разница между 504 и принятием | 03.300 − 03.040 = 260 мс |
| Подтверждённые факты | 1) app ждал ответа 2030 мс, записал WARNING upstream_timeout и вернул клиенту 504. 2) notification получил запрос через 40 мс и принял уведомление уже после 504, то есть операция в нём выполнилась, хотя клиент получил ошибку |
| Гипотеза | Обработка в notification замедлилась: от получения до принятия прошло 2260 мс против 130 мс у r-101. Порог около 2 с совпадает с `notification_timeout_seconds = 2.0` в `app/config.py`, если пример взят по этому контракту |
| Нужные данные | длительность этапов внутри notification, ресурсы notification за 10:00:01–10:00:04, его WARNING/ERROR за интервал, повторы и сетевые ошибки между app и notification |

Классификация: notification_requested, request_received, notification_accepted и r-101 — штатные
события (INFO); upstream_timeout — предупреждение (WARNING); request_completed 504 — ошибка
операции (ERROR). notification_accepted не подтверждает доставку адресату. POST после 504
автоматически повторять нельзя: уведомление уже принято, повтор его продублирует.

| Учебный пример | Событие и уровень | Интерпретация |
| --- | --- | --- |
| WARNING | app 10:00:03.030 upstream_timeout (r-102) | Зависимость не ответила за ~2 с |
| ERROR | app 10:00:03.040 request_completed: 504 (r-102) | Клиент получил ошибку тайм-аута, хотя notification через 260 мс операцию принял |

## Что подтверждено и что дальше

Подтверждено: оба запроса клиента дошли через Nginx до app и получили 200 и 404; в app,
notification и db за 10 минут нет WARNING и ERROR; найденные FATAL в db объясняются остановками
контейнера и одной ошибкой команды в ЛР 45.

Не хватает: `request_id` и длительности запроса в журнале app, поэтому записи связываются только по
времени, пути и User-Agent. Часы клиента и VM расходятся на десятые доли секунды.

Дальше нужно: включить в app структурированный журнал (JSON) с `request_id`, `duration_ms` и
`status`, передавать `X-Request-ID` из Nginx в app и notification, собирать журналы в одно место
(ЛР 53).

## Фильтры для повседневной работы (СРСП № 36)

```bash
# ошибки app за 10 минут (текстовый журнал uvicorn и Python)
sudo docker compose logs --since 10m -t app 2>&1 | grep -E '" 5[0-9]{2} |ERROR|CRITICAL|Traceback'
# предупреждения notification
sudo docker compose logs --since 1h -t notification 2>&1 | grep -Ei 'warning|timeout'
# все записи одного запроса (когда появится request_id)
sudo docker compose logs --since 1h -t app notification 2>&1 | grep 'request_id=r-102'
# то же для JSON-журнала
sudo docker compose logs --no-log-prefix --since 1h app notification | jq -c 'select(.request_id == "r-102")'
```

Поля для централизованного поиска: `timestamp` (UTC, ISO 8601), `service`, `level`, `event`,
`request_id`, `method`, `path`, `status`, `duration_ms`, `upstream` (для вызовов зависимостей),
`host`/`container`, `version`. Адрес клиента — только в обезличенном или усечённом виде.
