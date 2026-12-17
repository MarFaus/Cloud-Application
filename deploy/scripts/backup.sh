#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
# Переход в корневой каталог проекта
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"
# Каталог резервных копий
BACKUP_DIR="$PROJECT_DIR/backups"
mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
# Получение параметров подключения
DB_USER=$(docker compose exec -T db \
printenv POSTGRES_USER)
DB_NAME=$(docker compose exec -T db \
printenv POSTGRES_DB)
# Формирование имени файла
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/cloudapp_${DATE}.dump"
TEMP_FILE="${BACKUP_FILE}.tmp"
# Удаление временного файла при завершении
trap 'rm -f "$TEMP_FILE"' EXIT
echo "Starting database backup..."
# Создание резервной копии
docker compose exec -T db pg_dump \
-U "$DB_USER" \
-d "$DB_NAME" \
-Fc > "$TEMP_FILE"
# Проверка размера файла
test -s "$TEMP_FILE"
# Проверка читаемости архива
docker compose exec -T db pg_restore \
--list < "$TEMP_FILE" > /dev/null
# Сохранение проверенной копии
mv "$TEMP_FILE" "$BACKUP_FILE"
# Формирование контрольной суммы (ЛР 45): относительное имя архива,
# чтобы комплект можно было проверить после переноса в другой каталог
(
cd "$BACKUP_DIR"
ARCHIVE_NAME=$(basename "$BACKUP_FILE")
sha256sum "$ARCHIVE_NAME" \
> "${ARCHIVE_NAME}.sha256.tmp"
mv -- \
"${ARCHIVE_NAME}.sha256.tmp" \
"${ARCHIVE_NAME}.sha256"
)
test -s "${BACKUP_FILE}.sha256"
echo "Backup completed successfully"
echo "File: $BACKUP_FILE"
