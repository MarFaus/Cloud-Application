# Эксплуатационный паспорт: учебная копия Cloud Application

Дата проверки: 22.12.2026 (10:49–10:52 UTC). Значения взяты из прогона приёмки ЛР 60.

| Параметр | Значение |
|---|---|
| Назначение | изолированная учебная копия для приёмки и тренировки эксплуатации, не рабочая среда |
| Узел | Linux-VM WSL2 Ubuntu 22.04, Docker Engine |
| Проект Compose | `cloudapp-lab-student`, `/opt/cloudapp-lab/deploy/compose.yaml` |
| Адрес | `https://cloudapp.test:18443` (Nginx, на 127.0.0.1), app на 127.0.0.1:18080 |
| Сертификат | учебный CA `/etc/cloud-application/pki/ca/ca.crt` (ЛР 42), закрытый ключ не копируется |
| Коммит репозитория | `715256c` (ветка `release/0.8`) на момент прогона |
| Хранилище | PostgreSQL 16, отдельные тома учебного проекта |
| Тестовая запись | id=1, `control-record.txt`, 26 байт |
| Мониторинг | `cloudapp-mon`: exporter, Prometheus :9090, Grafana :3000, Alertmanager |

| Сервис | Образ | ID образа (sha256, начало) | Роль |
|---|---|---|---|
| app | `cloud-application:0.8` | `0cfa9f7e729f` | основной API |
| notification | `cloud-notification:0.8` | `b2cb19ca6b7a` | уведомления |
| db | `postgres:16` | `3950ad7c3148` | база данных |
| migrate | `cloud-application:0.8` | `0cfa9f7e729f` | миграция, завершается с кодом 0 |

Точки контроля: `/status`, `/status/dependencies`, `GET /objects`, `dc ps -a`, журнал app, `lab_api_probe_success`.
Образ 0.8.1 с `GET /health` (ЛР 59) в этой приёмке не использовался.
Авторизации и учётных записей в 0.8 нет: копию нельзя открывать наружу.

Запуск и диагностика: [runbook.md](runbook.md). Результат приёмки: [acceptance60.md](acceptance60.md).

## Связанные материалы (ЛР 41–59, лекция 36)
- Резервные копии и восстановление БД: ЛР 41, 44, 45.
- HTTPS через Nginx и сетевые ограничения: ЛР 42, 43.
- Тестирование: ЛР 46–48 ([test-plan](../testing/test-plan.md), [test-results](../testing/test-results.md), [defects](../testing/defects.md)).
- Нагрузка и производительность: ЛР 49, 50. Безопасность: ЛР 51.
- Журналы: ЛР 52, 53 ([central-logging](../testing/central-logging.md)).
- Мониторинг и диагностика: ЛР 54–57 ([incident57](../testing/incident57.md)).
- Восстановление сервиса: ЛР 58. Выпуск и откат: ЛР 59.
- Эксплуатационная документация: лекция 36.
