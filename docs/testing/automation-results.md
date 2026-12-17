# Результаты автоматизированного тестирования (ЛР 48)

| Параметр | Значение |
| --- | --- |
| Дата | 17.12.2026 |
| Проект | Cloud Application 0.8, ветка `release/0.8`, коммит перед тестами `1b73a8d` |
| Стенд | Ubuntu 22.04 (WSL2), Docker Compose, Nginx `https://cloudapp.test` (172.25.0.29) |
| Клиент | Windows 11, Python 3.10.11, pytest 9.2.0, httpx 0.29.0, окружение `.venv-test` |
| Набор | `tests/test_lr48_api.py`, 5 функций |
| Доверие TLS | `ssl.create_default_context(cafile=CLOUDAPP_CA)`, без `verify=False` |

Файл hosts на клиенте не менялся. Имя `cloudapp.test` подставляется в тестовом транспорте
по переменной `CLOUDAPP_RESOLVE` (как `curl --resolve`): запрос уходит на IP сервера,
а заголовок Host, SNI и проверка сертификата идут по имени `cloudapp.test`.

## Запуски основного набора

| Функция | Случай | Запуск 1 (`-v`) | Запуск 2 (`-q`) | Итоговый запуск |
| --- | --- | --- | --- | --- |
| `test_tc001_status` | TC-001 | PASSED | PASSED | PASSED |
| `test_tc002_https` | TC-002 | PASSED | PASSED | PASSED |
| `test_tc003_docs` | TC-003 | PASSED | PASSED | PASSED |
| `test_tc003_openapi` | TC-003 | PASSED | PASSED | PASSED |
| `test_tc008_unauthenticated` | TC-008 | FAILED (404 ≠ 401) | FAILED | FAILED |
| **Итог** | | 4 passed, 1 failed | 4 passed, 1 failed | 4 passed, 1 failed |

PASSED 4, FAILED 1, ERROR 0, SKIPPED 0. TC-003 пройден: прошли обе функции.

Причина FAILED в `test_tc008_unauthenticated`: в версии 0.8 нет аутентификации, `/auth/me`
отвечает 404. Это не ошибка окружения (остальные запросы по тому же соединению прошли),
а несоответствие требованию REQ-07. Записано как [DEF-001](defects.md).

## Контролируемый отказ

В `test_tc001_status` ожидание временно изменено на `== 201` и запущена только эта функция:
`assert 200 == 201`, `1 failed`. После этого ожидание возвращено к 200 (поиск `== 201` по
файлу даёт 0 совпадений) и выполнен итоговый запуск всего набора с тем же результатом,
что и до опыта. Значит, тест действительно ловит расхождение кода ответа.

## Самостоятельные задания (`tests/test_lr48_selfwork.py`)

| Функция | Окружение | Результат |
| --- | --- | --- |
| `test_tc006_missing_object_local` | TestClient, временная SQLite | PASSED (404, `Object not found`) |
| `test_tc007_missing_file_local` | TestClient, временная SQLite | PASSED (422, `loc = body.file`, объектов не прибавилось) |
| `test_tc001_status_testclient` | TestClient, временная SQLite | PASSED (`database = sqlite`) |
| `test_tc006_missing_object_https` | стенд по HTTPS, только чтение | PASSED |
| `test_tc007_missing_file_https` | стенд по HTTPS, отказ до записи | PASSED |

Итог: 5 passed. Фикстура `local_client` проверяет, что движок базы — SQLite во временном
каталоге, и только потом создаёт TestClient, так что рабочая PostgreSQL не задета.

Журналы запусков сохранены в отчёте по ЛР 48 (каталог `lr48/logs` репозитория отчётов).
