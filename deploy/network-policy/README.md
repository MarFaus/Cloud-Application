# Сетевая политика Cloud Application (UFW + Nginx)

Ограничивает внешний доступ к Nginx (HTTP 80, HTTPS 443) одним разрешённым клиентом. Приложение `app`
опубликовано только на `127.0.0.1:8080`, PostgreSQL и Notification Service — только во внутренней сети Compose.
Дополнительно Nginx ограничивает отдельный ресурс `/lr43-access-check` директивами `allow`/`deny`.

| Параметр | Назначение | Учебный стенд |
|---|---|---|
| `LAB_IF` | интерфейс, на котором фильтруется трафик | `eth0` |
| `VM_LAB_IP` | адрес сервера, на котором слушает Nginx | `172.25.0.29` |
| `CLIENT_IP` | разрешённый клиент | `172.25.0.1` |

Рабочий файл параметров: `/etc/cloud-application/network-policy-lr43.env` (права 640, в репозиторий не попадает),
шаблон — `network-policy.env.example`.

## Предварительные требования

- Установлен UFW (`sudo apt install -y ufw`), административный доступ к серверу сохранён (SSH-правило или консоль).
- Nginx слушает только `VM_LAB_IP:80` и `VM_LAB_IP:443` (`deploy/nginx/cloudapp.conf`), сайт `default` отключён.
- Сценарий сам UFW не включает: если `ufw status` = inactive, он завершится с ошибкой.

## Установка

```bash
sudo install -m 755 cloudapp-lr43-network-policy.sh /usr/local/sbin/
sudo install -m 640 network-policy.env.example /etc/cloud-application/network-policy-lr43.env   # затем указать свои значения
sudo bash -n /usr/local/sbin/cloudapp-lr43-network-policy.sh
```

## Применение

```bash
sudo /usr/local/sbin/cloudapp-lr43-network-policy.sh status   # текущие правила
sudo /usr/local/sbin/cloudapp-lr43-network-policy.sh apply    # 2 allow для CLIENT_IP выше 2 deny для остальных
sudo /usr/local/sbin/cloudapp-lr43-network-policy.sh remove   # удалить только 4 правила этой политики
```

Повторный `apply` не создаёт дублей (UFW пишет `Skipping inserting existing rule`). Правила UFW сохраняются
сами (`/etc/ufw/user.rules`), отдельный systemd unit не нужен: проверить `systemctl is-enabled ufw`, `sudo ufw reload`.

## Проверка

```powershell
Test-NetConnection -ComputerName 172.25.0.29 -Port 443          # True для разрешённого клиента
curl.exe --ssl-no-revoke --cacert cloudapp-lab-ca.crt --resolve cloudapp.test:443:172.25.0.29 https://cloudapp.test/status
```

Порты 8080, 5432 и 9000 снаружи должны быть недоступны. Журналы: `journalctl -k | grep UFW`, `/var/log/ufw.log`,
`/var/log/nginx/cloudapp.access.log` (403 для запрещённого ресурса), `cloudapp.error.log` («access forbidden by rule»).

## Подводные камни

- `ufw insert 1` на пустом списке правил падает с `Invalid position '1'`: первое правило добавлять обычной
  командой (`ufw deny ...`), дальше — через `insert`.
- Временный запрет с теми же полями, что у разрешающего правила, UFW пропускает как существующий. Для эксперимента
  использовать другой набор полей, например `deny in on eth0 from CLIENT_IP to any port 443 proto tcp`.
- Явные `deny`-правила в журнал не пишутся; `[UFW BLOCK]` появляется для пакетов, отброшенных политикой по умолчанию
  (уровень `ufw logging low`).
- После смены `listen` в Nginx `systemctl reload` может оставить старые сокеты `0.0.0.0` — нужен `systemctl restart nginx`.
- Nginx привязан к конкретному IP. Если адрес интерфейса изменится (WSL после перезапуска), Nginx не запустится:
  обновить `listen` в конфигурации Nginx и `VM_LAB_IP`/`CLIENT_IP` в файле параметров, затем `remove` и `apply`.
