BEGIN;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM agronomic_event
        WHERE corrects_event_id IS NOT NULL
        GROUP BY corrects_event_id
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Existing agronomic event correction branches must be reconciled before applying 006';
    END IF;
END;
$$;

CREATE UNIQUE INDEX agronomic_event_one_correction_per_source
    ON agronomic_event (corrects_event_id)
    WHERE corrects_event_id IS NOT NULL;

COMMIT;
