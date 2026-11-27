# Nginx: reverse proxy и HTTPS для Cloud Application

Nginx установлен на Linux-host и служит единой точкой входа в Cloud Application. Приложение работает в Docker Compose
и опубликовано только на `127.0.0.1:8080` (внутренний порт контейнера app — 8000).

| Параметр | Значение |
|---|---|
| Доменное имя | `cloudapp.test` (на клиенте — запись в hosts или `curl --resolve`) |
| HTTP | порт 80, только `301` на `https://cloudapp.test$request_uri` |
| HTTPS | порт 443, TLSv1.2 / TLSv1.3, TLS termination на Nginx |
| Upstream | `http://127.0.0.1:8080` |
| Конфигурация | `/etc/nginx/sites-available/cloudapp` (копия — `cloudapp.conf`) |
| Сертификат и ключ | `/etc/nginx/tls/cloudapp/cloudapp.crt`, `cloudapp.key` |
| Учебный CA | `/etc/cloud-application/pki/ca/ca.crt`, `ca.key` |
| Журналы | `/var/log/nginx/cloudapp.access.log`, `cloudapp.error.log` |

Ключи, CSR и материалы CA в репозиторий не попадают (см. `.gitignore`). На новом сервере их выпускают заново.

## Развёртывание на новом сервере

```bash
sudo apt install -y nginx openssl curl
# публикация app только на loopback: в deploy/.env APP_PUBLISH_IP=127.0.0.1
sudo docker compose up -d --no-deps app
sudo docker compose port app 8000          # 127.0.0.1:8080
```

### Учебный центр сертификации и сертификат сервера

```bash
sudo install -d -m 700 /etc/cloud-application/pki/ca /etc/nginx/tls/cloudapp
sudo openssl genrsa -out /etc/cloud-application/pki/ca/ca.key 3072
sudo chmod 600 /etc/cloud-application/pki/ca/ca.key
sudo openssl req -x509 -new -key /etc/cloud-application/pki/ca/ca.key -sha256 -days 365 \
  -out /etc/cloud-application/pki/ca/ca.crt -subj "/CN=Cloud Application Lab CA" \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign"

sudo openssl genrsa -out /etc/nginx/tls/cloudapp/cloudapp.key 2048
sudo chmod 600 /etc/nginx/tls/cloudapp/cloudapp.key
sudo openssl req -new -key /etc/nginx/tls/cloudapp/cloudapp.key \
  -out /etc/nginx/tls/cloudapp/cloudapp.csr -subj "/CN=cloudapp.test"
sudo cp cloudapp.ext /etc/nginx/tls/cloudapp/cloudapp.ext
sudo openssl x509 -req -in /etc/nginx/tls/cloudapp/cloudapp.csr \
  -CA /etc/cloud-application/pki/ca/ca.crt -CAkey /etc/cloud-application/pki/ca/ca.key -CAcreateserial \
  -out /etc/nginx/tls/cloudapp/cloudapp.crt -days 90 -sha256 -extfile /etc/nginx/tls/cloudapp/cloudapp.ext
sudo openssl verify -CAfile /etc/cloud-application/pki/ca/ca.crt /etc/nginx/tls/cloudapp/cloudapp.crt
```

### Подключение конфигурации

```bash
sudo cp cloudapp.conf /etc/nginx/sites-available/cloudapp
sudo ln -sfn /etc/nginx/sites-available/cloudapp /etc/nginx/sites-enabled/cloudapp
sudo nginx -t && sudo systemctl reload nginx     # reload — без разрыва текущих соединений
```

## Проверка

```bash
curl -I -H "Host: cloudapp.test" http://127.0.0.1/status                     # 301
sudo curl --cacert /etc/cloud-application/pki/ca/ca.crt \
  --resolve cloudapp.test:443:127.0.0.1 https://cloudapp.test/status         # 200
sudo openssl s_client -connect 127.0.0.1:443 -servername cloudapp.test \
  -CAfile /etc/cloud-application/pki/ca/ca.crt -verify_hostname cloudapp.test < /dev/null   # Verify return code: 0
sudo openssl x509 -in /etc/nginx/tls/cloudapp/cloudapp.crt -checkend 2592000 -noout       # срок > 30 дней
```

На клиент Windows передаётся только публичный `ca.crt`. `curl.exe` (Schannel) требует `--ssl-no-revoke`,
так как у учебного CA нет списка отзыва (CRL); проверка цепочки и имени при этом сохраняется.

## Диагностика

- `502 Bad Gateway` — Nginx работает, но upstream `127.0.0.1:8080` недоступен: `docker compose ps`, `cloudapp.error.log`.
- `404 Not Found` с JSON `{"detail":"Not Found"}` — ответ самого приложения: маршрута нет.
- Ошибка проверки имени при обращении по IP — в SAN сертификата только `DNS:cloudapp.test`.
