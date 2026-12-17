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
