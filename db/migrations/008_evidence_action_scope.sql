BEGIN;

ALTER TABLE ai_session
    ADD CONSTRAINT ai_session_id_zone_unique UNIQUE (id, zone_id);

ALTER TABLE evidence_record
    ADD CONSTRAINT evidence_record_id_zone_unique UNIQUE (id, zone_id),
    ADD CONSTRAINT evidence_record_session_zone_fk
        FOREIGN KEY (session_id, zone_id)
        REFERENCES ai_session (id, zone_id)
        ON DELETE CASCADE;

ALTER TABLE action_request
    ADD CONSTRAINT action_request_evidence_zone_fk
        FOREIGN KEY (evidence_id, zone_id)
        REFERENCES evidence_record (id, zone_id)
        ON DELETE SET NULL (evidence_id);

ALTER TABLE evidence_link
    ADD COLUMN tool_call_id UUID REFERENCES tool_call (id) ON DELETE CASCADE;

CREATE OR REPLACE FUNCTION validate_evidence_tool_call_scope()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    evidence_zone_id TEXT;
BEGIN
    SELECT zone_id
      INTO evidence_zone_id
      FROM evidence_record
     WHERE id = NEW.evidence_id;

    IF evidence_zone_id IS NULL THEN
        RAISE EXCEPTION 'Evidence record does not exist'
            USING ERRCODE = '23503';
    END IF;

    IF NEW.tool_call_id IS NOT NULL AND NOT EXISTS (
        SELECT 1
        FROM tool_call AS tc
        JOIN ai_turn AS t ON t.id = tc.turn_id
        JOIN evidence_record AS er ON er.id = NEW.evidence_id
        WHERE tc.id = NEW.tool_call_id
          AND t.session_id = er.session_id
    ) THEN
        RAISE EXCEPTION 'Evidence tool call must belong to the same session'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.evidence_type = 'sensor' AND NEW.tool_call_id IS NULL THEN
        RAISE EXCEPTION 'Sensor evidence must reference a persisted tool call'
            USING ERRCODE = '23514';
    END IF;

    IF NEW.evidence_type = 'image' AND NOT EXISTS (
        SELECT 1
        FROM vision_run AS vr
        JOIN image_record AS i ON i.id = vr.image_id
        LEFT JOIN camera AS c ON c.id = i.camera_id
        WHERE vr.id::text = NEW.reference_id
          AND (i.camera_id IS NULL OR c.zone_id = evidence_zone_id)
    ) THEN
        RAISE EXCEPTION 'Image evidence reference is missing or belongs to another zone'
            USING ERRCODE = '23503';
    END IF;

    IF NEW.evidence_type = 'knowledge' AND NOT EXISTS (
        SELECT 1 FROM knowledge_chunk WHERE id::text = NEW.reference_id
    ) THEN
        RAISE EXCEPTION 'Knowledge evidence reference does not exist'
            USING ERRCODE = '23503';
    END IF;

    IF NEW.evidence_type = 'farm_event' AND NOT EXISTS (
        SELECT 1
        FROM agronomic_event
        WHERE id = NEW.reference_id
          AND zone_id = evidence_zone_id
    ) THEN
        RAISE EXCEPTION 'Farm-event evidence reference is missing or belongs to another zone'
            USING ERRCODE = '23503';
    END IF;

    RETURN NEW;
END;
$$;

UPDATE evidence_link AS el
   SET tool_call_id = (
       SELECT tc.id
       FROM evidence_record AS er
       JOIN ai_turn AS t ON t.session_id = er.session_id
       JOIN tool_call AS tc ON tc.turn_id = t.id
       WHERE er.id = el.evidence_id
         AND el.evidence_type = 'sensor'
         AND tc.tool_name = 'get_sensor_series'
         AND tc.created_at <= er.created_at
       ORDER BY tc.created_at DESC, tc.id
       LIMIT 1
   )
 WHERE el.evidence_type = 'sensor';

CREATE TRIGGER evidence_link_tool_call_scope
BEFORE INSERT OR UPDATE ON evidence_link
FOR EACH ROW EXECUTE FUNCTION validate_evidence_tool_call_scope();

COMMIT;
