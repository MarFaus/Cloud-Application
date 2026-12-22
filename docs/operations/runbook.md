# Runbook: учебная копия Cloud Application

Только для изолированной копии: проект `cloudapp-lab-student`, каталог `/opt/cloudapp-lab/deploy`, файл `compose.yaml`.
На рабочем стенде и с рабочими данными эти команды не выполнять. Адреса и версии: [passport.md](passport.md).

```bash
cd /opt/cloudapp-lab/deploy
P=cloudapp-lab-student; F=compose.yaml
dc() { sudo docker compose -p "$P" -f "$F" "$@"; }
CA=/etc/cloud-application/pki/ca/ca.crt
chk() { curl --cacert $CA --resolve cloudapp.test:18443:127.0.0.1 --max-time 5 -sS "https://cloudapp.test:18443$1"; }
```

## Запуск
1. `dc config --quiet && dc config --services && dc config --images` (полную конфигурацию не выводить, там секреты).
2. `dc up -d --no-build --pull never`
3. `dc ps -a`: db и app `Up (healthy)`, notification `Up`, migrate `Exited (0)`.
4. `dc logs --since 5m --tail 30 -t app`

## Проверки

| Проверка | Команда | Ожидается |
|---|---|---|
| Статус | `chk /status` | 200 |
| Зависимости | `chk /status/dependencies` | 200, зависимости доступны |
| Чтение тестовой записи | `chk /objects` | запись id=1 `control-record.txt`, 26 байт |
| Маршрут авторизации | `chk /auth/me` | 404: авторизации в 0.8 нет |
| Smoke ЛР48 (с клиента, где есть pytest; в venv на VM его нет) | `pytest tests/test_lr48_api.py` с `CLOUDAPP_URL`, `CLOUDAPP_CA`, `CLOUDAPP_RESOLVE` | 4 проходят, TC-008 падает (DEF-001) |

## Мониторинг
Стек ЛР 54–56 (`cloudapp-mon`), Prometheus на 127.0.0.1:9090.

```bash
python3 /opt/monitor54-56/promq.py up
python3 /opt/monitor54-56/promq.py lab_api_probe_success   # 1 = доступно
python3 /opt/monitor54-56/promq.py lab_api_http_status
sudo docker stats --no-stream $(dc ps -q)
```

Оповещения: `http://127.0.0.1:9090/api/v1/alerts` (правило LabApiUnavailable, ЛР 56).

## Диагностика (по ЛР 57)
Сначала собрать доказательства, потом перезапускать: симптом (`chk /status`), `dc ps -a`,
`dc logs --since 10m --tail 30 -t app`, `docker inspect` (статус, код выхода, FinishedAt),
`dc exec -T db pg_isready`, метрики и оповещения.

## Восстановление (по ЛР 58)
Если app остановлен штатно и db здорова: `dc start app`, затем `chk /status` и `chk /objects`.

## Выпуск и откат образа
См. [docs/testing/release59.md](../testing/release59.md). Резервные копии БД: отчёты ЛР 41, 44, 45.

## Условия остановки
Прекратить и согласовать с ответственным, если: проект, тома или БД не совпадают с паспортом; есть bind-mount
к рабочим данным; нет локального образа; migrate завершился не с кодом 0; db не `healthy`; симптом не похож
на описанный выше; тестовая запись не читается после восстановления.
Запрещено: `down -v`, `prune`, удаление томов, произвольные миграции, копирование `.env` и ключей в репозиторий.
