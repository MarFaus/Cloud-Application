#!/usr/bin/env bash
# ЛР 45. Проверка эталонного комплекта резервной копии и контрольное восстановление.
# Использование: sudo ./scripts/verify-backup.sh <каталог-комплекта>
# В каталоге должны лежать cloudapp_reference.dump, expected_records.csv,
# expected_count.txt, expected_structure.csv и SHA256SUMS.
set -Eeuo pipefail
umask 077

# Каталог развёртывания проекта
DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$DEPLOY_DIR"

# Проверка аргументов
if [[ $# -ne 1 ]]; then
    echo "Usage: $0 <verification-directory>"
    exit 2
fi

CHECK_DIR=$(realpath -e "$1")
if [[ ! -d "$CHECK_DIR" ]]; then
    echo "Verification directory not found"
    exit 1
fi

BACKUP_FILE="$CHECK_DIR/cloudapp_reference.dump"

# Отдельный каталог результатов каждого запуска
RESULT_DIR=$(mktemp -d "$CHECK_DIR/run_XXXXXXXX")
REPORT_FILE="$RESULT_DIR/report.txt"
exec > >(tee "$REPORT_FILE") 2>&1
trap 'echo "Overall result: FAIL"' ERR

echo "Cloud Application backup verification"
echo "Started: $(date --iso-8601=seconds)"
echo "Archive: $BACKUP_FILE"
echo "Results: $RESULT_DIR"

# Параметры PostgreSQL берём из контейнера, а не из файлов на диске
DB_USER=$(docker compose exec -T db printenv POSTGRES_USER)
DB_NAME=$(docker compose exec -T db sh -c 'printf "%s" "${POSTGRES_DB:-$POSTGRES_USER}"')
: "${DB_USER:?Database user is missing}"
: "${DB_NAME:?Database name is missing}"

# Проверка обязательных файлов
for REQUIRED_FILE in \
    cloudapp_reference.dump \
    expected_records.csv \
    expected_count.txt \
    expected_structure.csv \
    SHA256SUMS
do
    test -s "$CHECK_DIR/$REQUIRED_FILE"
done
echo "Required files: PASS"

# Проверка контрольных сумм. Подоболочка стоит в условии if, чтобы
# ловушка ERR не срабатывала дважды (в подоболочке и в основном сценарии)
if ! (cd "$CHECK_DIR" && sha256sum --strict -c SHA256SUMS); then
    echo "SHA-256 verification: FAIL"
    echo "Overall result: FAIL"
    exit 1
fi
echo "SHA-256 verification: PASS"

# Проверка структуры архива
docker compose exec -T db pg_restore --list < "$BACKUP_FILE" \
    > "$RESULT_DIR/archive_contents.txt"
test -s "$RESULT_DIR/archive_contents.txt"
echo "Archive inspection: PASS"

# Создание отдельной контрольной базы
CHECK_DB="cloudapp_lr45_$(date +%s)_${RANDOM}"
if [[ "$CHECK_DB" == "$DB_NAME" || "$CHECK_DB" != cloudapp_lr45_* ]]; then
    echo "Unsafe verification database name"
    exit 1
fi
docker compose exec -T db createdb -U "$DB_USER" -T template0 "$CHECK_DB"
echo "Verification database: $CHECK_DB"

# Контрольное восстановление
START_NS=$(date +%s%N)
docker compose exec -T db pg_restore \
    -U "$DB_USER" \
    -d "$CHECK_DB" \
    --no-owner \
    --no-privileges \
    --exit-on-error \
    --single-transaction \
    --verbose \
    < "$BACKUP_FILE" \
    > "$RESULT_DIR/restore.log" 2>&1
END_NS=$(date +%s%N)
echo "Control restore: PASS"
echo "Restore duration: $(( (END_NS - START_NS) / 1000000 )) ms"

# Проверка количества записей
docker compose exec -T db psql -X -At -v ON_ERROR_STOP=1 \
    -U "$DB_USER" -d "$CHECK_DB" \
    -c "SELECT COUNT(*) FROM lr44_lab.backup_test;" \
    > "$RESULT_DIR/actual_count.txt"
diff -u "$CHECK_DIR/expected_count.txt" "$RESULT_DIR/actual_count.txt"
echo "Record count: PASS"

# Проверка содержимого таблицы
docker compose exec -T db psql -X -v ON_ERROR_STOP=1 \
    -U "$DB_USER" -d "$CHECK_DB" \
    -c "COPY (
          SELECT id, description,
                 created_at AT TIME ZONE 'UTC' AS created_at_utc
          FROM lr44_lab.backup_test
          ORDER BY id
        ) TO STDOUT WITH (FORMAT CSV, HEADER TRUE);" \
    > "$RESULT_DIR/actual_records.csv"
diff -u "$CHECK_DIR/expected_records.csv" "$RESULT_DIR/actual_records.csv"
echo "Data verification: PASS"

# Проверка структуры таблицы
docker compose exec -T db psql -X -v ON_ERROR_STOP=1 \
    -U "$DB_USER" -d "$CHECK_DB" \
    -c "COPY (
          SELECT ordinal_position, column_name, data_type, is_nullable,
                 is_identity, identity_generation,
                 character_maximum_length, column_default
          FROM information_schema.columns
          WHERE table_schema = 'lr44_lab' AND table_name = 'backup_test'
          ORDER BY ordinal_position
        ) TO STDOUT WITH (FORMAT CSV, HEADER TRUE);" \
    > "$RESULT_DIR/actual_structure.csv"
diff -u "$CHECK_DIR/expected_structure.csv" "$RESULT_DIR/actual_structure.csv"
echo "Structure verification: PASS"

# Проверка ограничений целостности
docker compose exec -T db psql -X -v ON_ERROR_STOP=1 \
    -U "$DB_USER" -d "$CHECK_DB" \
    < "$DEPLOY_DIR/scripts/verify-constraints.sql" \
    > "$RESULT_DIR/constraints.log" 2>&1
grep -Fq "NOT NULL verification: PASS" "$RESULT_DIR/constraints.log"
grep -Fq "Primary key verification: PASS" "$RESULT_DIR/constraints.log"
grep -Fq "Identity verification: PASS" "$RESULT_DIR/constraints.log"
echo "Constraints verification: PASS"

# Завершение проверки
echo "Overall result: PASS"
echo "Finished: $(date --iso-8601=seconds)"
echo "Report: $REPORT_FILE"
# Контрольная база не удаляется автоматически: она нужна для разбора
echo "Verification database retained: $CHECK_DB"
