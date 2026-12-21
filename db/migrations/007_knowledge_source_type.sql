BEGIN;

UPDATE knowledge_document
   SET source_type = 'derived'
 WHERE source_type = 'public';

COMMIT;
