ALTER TABLE evidence_record
    DROP CONSTRAINT IF EXISTS evidence_record_status_check;

ALTER TABLE evidence_record
    ADD CONSTRAINT evidence_record_status_check
    CHECK (
        status IN (
            'sufficient',
            'insufficient_evidence',
            'conflicting_evidence',
            'blocked',
            'superseded'
        )
    );
