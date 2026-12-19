# Результаты тестирования

## ЛР 46: пробное выполнение (17.12.2026, 11:32 UTC)

Клиент Windows 11 (172.25.0.1) → Nginx `cloudapp.test` (172.25.0.29:443) → app 0.8.

| ID теста | Ожидаемый результат | Фактический результат | Статус |
| --- | --- | --- | --- |
| TC-001 | HTTP 200, `status: ok`, `version: 0.8` | `HTTP/1.1 200 OK`, `{"status":"ok", ... "version":"0.8", ...}` | PASS |
| TC-002 | TLS успешно проверяется | — | NOT RUN |
| TC-003 | Swagger UI доступен | — | NOT RUN |
| TC-004 | Корректные сведения об объекте | — | NOT RUN |
| TC-005 | Объект создан, 201 | — | NOT RUN |
| TC-006 | HTTP 404, `Object not found` | `GET /objects` → `[]` (объектов нет); `GET /objects/999999` → `HTTP/1.1 404 Not Found`, `{"detail":"Object not found"}` | PASS |
| TC-007 | Ошибка валидации, объект не создан | — | NOT RUN |
| TC-008 | HTTP 401 | — | NOT RUN (в 0.8 нет аутентификации, при выполнении будет BLOCKED) |
| TC-009 | Объект удалён, затем 404 | — | NOT RUN |
| TC-010 | HTTP 404 | — | NOT RUN |

Замечание к контракту: в `openapi.json` для `GET /objects/{object_id}` описаны только ответы
200 и 422, а фактический ответ на отсутствующий объект 404. Тест прошёл, но 404 стоит
добавить в описание маршрута (`responses={404: ...}` в FastAPI).

Остальные случаи будут выполнены на этапе функционального и API-тестирования.

## ЛР 47: функциональное и API-тестирование (19.12.2026, 18:50 UTC)

Версия `7c7a746`, клиент Windows 11 → Nginx `cloudapp.test:443` → app 0.8. Users API в 0.8 нет,
TC-004–TC-007 выполнялись на Objects API (так они и описаны в ЛР 46). Тестовые объекты
`lr47-*` после проверки удалены, в конце `GET /objects` → `[]`, `/status` → 200.

| Тест / данные | Ожидаемый | Фактический | Статус |
| --- | --- | --- | --- |
| TC-001 | 200, `status: ok`, `version: 0.8` | 200, `{"status":"ok", ... "version":"0.8", ...}` | PASS |
| TC-002 | TLS проверяется, без CA отказ | с CA 200; без `--cacert` код выхода curl 60; сертификат `CN = cloudapp.test`, выдан `Cloud Application Lab CA`, до 25.02.2027, `Verify return code: 0` | PASS |
| TC-003 | `/docs` и `openapi.json` доступны | `/docs` 200 `text/html`, заголовок «CloudApplication - Swagger UI»; `info.version = 0.8`, `/objects` есть | PASS |
| TC-004 | 200, поля совпадают | `GET /objects/1` → 200, `lr47-ok.txt`, 26 байт; download отдаёт исходный текст | PASS |
| TC-005 / TD-01 | 201, объект создан | 201, `id = 1`, `size_bytes = 26` | PASS |
| TC-005 / TD-05 | 201, 1 000 000 байт принято | 201, `id = 2`, `size_bytes = 1000000` | PASS |
| TC-006 | 404 | id 999999 в списке нет; 404 `{"detail":"Object not found"}` | PASS |
| TC-007 / TD-02 | 422, `loc = body.file` | 422, `missing`, `["body","file"]` | PASS |
| TC-007 / TD-03 | 422 | 422, `missing`, `["body","file"]` | PASS |
| TC-007 / TD-04 | 422, `int_parsing` | 422, `int_parsing`, `["path","object_id"]` | PASS |
| TC-007 / TD-06 | 413 от Nginx | 413 Request Entity Too Large; объектов до и после 2 | PASS |
| TC-008 | 401 | 404 `{"detail":"Not Found"}` (DEF-001) | FAIL |
| TC-009 (СРСП 31) | 200, затем GET 404 | 200 `{"message":"Object deleted","id":1}`, GET → 404 | PASS |
| TC-010 (СРСП 31) | 404 | 404 `{"detail":"Object not found"}` | PASS |

Итог по восьми обязательным случаям: PASS 7 (TC-001–TC-007), FAIL 1 (TC-008), BLOCKED 0,
NOT RUN 0. Доля успешных 7 / 8 = 87,5 %. С TC-009 и TC-010: 9 PASS из 10.
Новых дефектов нет, TC-008 подтверждает открытый DEF-001. Проверка 403 (роль viewer) —
BLOCKED: в 0.8 нет учётных записей и ролей.

## ЛР 48: автоматизированные проверки (17.12.2026)

Подробности в [automation-results.md](automation-results.md).

| ID теста | Автотест | Фактический результат | Статус |
| --- | --- | --- | --- |
| TC-001 | `test_tc001_status` | 200, `status: ok` | PASS |
| TC-002 | `test_tc002_https` | HTTPS, сертификат проверен по учебному CA, 200 | PASS |
| TC-003 | `test_tc003_docs`, `test_tc003_openapi` | `/docs` 200 (Swagger UI), `/openapi.json` 200, есть `/status` | PASS |
| TC-006 | `test_tc006_missing_object_*` | 404, `Object not found` (стенд и изолированное окружение) | PASS |
| TC-007 | `test_tc007_missing_file_*` | 422, `loc = body.file`, объектов не прибавилось | PASS |
| TC-008 | `test_tc008_unauthenticated` | 404 вместо 401: аутентификации в 0.8 нет | FAIL, [DEF-001](defects.md) |
