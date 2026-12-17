-- ЛР 45. Проверка ограничений целостности восстановленной таблицы lr44_lab.backup_test.
-- Запускать только в контрольной базе: каждый блок откатывается (ROLLBACK),
-- но последовательность id в контрольной базе может сдвинуться вперёд.

-- 1. Обязательность поля description (NOT NULL)
BEGIN;
DO $$
BEGIN
    BEGIN
        INSERT INTO lr44_lab.backup_test (description)
        VALUES (NULL);
        RAISE EXCEPTION 'NOT NULL verification: FAIL';
    EXCEPTION
        WHEN not_null_violation THEN
            RAISE NOTICE 'NOT NULL verification: PASS';
    END;
END
$$;
ROLLBACK;

-- 2. Уникальность первичного ключа
BEGIN;
DO $$
DECLARE
    existing_id INTEGER;
BEGIN
    SELECT MIN(id) INTO existing_id
    FROM lr44_lab.backup_test;

    IF existing_id IS NULL THEN
        RAISE EXCEPTION 'Primary key verification requires data';
    END IF;

    BEGIN
        INSERT INTO lr44_lab.backup_test (id, description)
        OVERRIDING SYSTEM VALUE
        VALUES (existing_id, 'Duplicate key test');
        RAISE EXCEPTION 'Primary key verification: FAIL';
    EXCEPTION
        WHEN unique_violation THEN
            RAISE NOTICE 'Primary key verification: PASS';
    END;
END
$$;
ROLLBACK;

-- 3. Автоматическая генерация идентификатора (GENERATED ALWAYS AS IDENTITY)
BEGIN;
DO $$
DECLARE
    previous_max INTEGER;
    new_id INTEGER;
BEGIN
    SELECT COALESCE(MAX(id), 0) INTO previous_max
    FROM lr44_lab.backup_test;

    INSERT INTO lr44_lab.backup_test (description)
    VALUES ('LR45 identity verification')
    RETURNING id INTO new_id;

    IF new_id <= previous_max THEN
        RAISE EXCEPTION 'Identity verification: FAIL';
    END IF;

    RAISE NOTICE 'Identity verification: PASS, new id = %', new_id;
END
$$;
ROLLBACK;
