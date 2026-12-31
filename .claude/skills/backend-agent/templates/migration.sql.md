# templates/migration.sql — expand/contract, reversible
-- UP (expand: additive, nullable/defaulted, backward-compatible)
-- ALTER TABLE wallet ADD COLUMN category_source text NOT NULL DEFAULT 'pipeline';
-- CREATE UNIQUE INDEX CONCURRENTLY ... ;   -- online where supported
-- DOWN (rollback)
-- ALTER TABLE wallet DROP COLUMN category_source;
-- Destructive changes: split across releases; confirm data?/backup?/rollback? first.
