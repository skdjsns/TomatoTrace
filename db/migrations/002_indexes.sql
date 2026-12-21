BEGIN;

CREATE INDEX sensor_reading_observed_at_idx
    ON sensor_reading (observed_at DESC);

CREATE INDEX sensor_reading_device_observed_idx
    ON sensor_reading (device_id, observed_at DESC);

CREATE INDEX sensor_reading_quality_idx
    ON sensor_reading (quality_flag, observed_at DESC)
    WHERE quality_flag <> 'valid';

CREATE INDEX agronomic_event_zone_occurred_idx
    ON agronomic_event (zone_id, occurred_at DESC);

CREATE INDEX agronomic_event_corrects_idx
    ON agronomic_event (corrects_event_id)
    WHERE corrects_event_id IS NOT NULL;

CREATE INDEX image_record_captured_idx
    ON image_record (captured_at DESC);

CREATE INDEX vision_run_image_started_idx
    ON vision_run (image_id, started_at DESC);

CREATE INDEX knowledge_chunk_document_idx
    ON knowledge_chunk (document_id, chunk_index);

CREATE INDEX evidence_record_session_idx
    ON evidence_record (session_id, audit_version DESC);

CREATE INDEX action_request_status_created_idx
    ON action_request (status, created_at DESC);

CREATE INDEX import_batch_created_idx
    ON import_batch (created_at DESC);

CREATE INDEX audit_log_created_idx
    ON audit_log (created_at DESC);

COMMIT;
