BEGIN;

CREATE DOMAIN source_type_code AS TEXT
    CHECK (VALUE IN ('public', 'mock', 'derived'));

CREATE DOMAIN quality_flag_code AS TEXT
    CHECK (VALUE IN ('valid', 'missing', 'outlier', 'device_offline', 'conflict'));

CREATE DOMAIN action_status_code AS TEXT
    CHECK (VALUE IN ('proposed', 'validated', 'approved', 'rejected', 'simulated', 'succeeded', 'failed'));

CREATE TABLE app_user (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('observer', 'admin', 'service')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE greenhouse (
    id TEXT PRIMARY KEY,
    greenhouse_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    location_label TEXT NOT NULL,
    source_type source_type_code NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE zone (
    id TEXT PRIMARY KEY,
    greenhouse_id TEXT NOT NULL REFERENCES greenhouse(id) ON DELETE RESTRICT,
    zone_code TEXT NOT NULL,
    name TEXT NOT NULL,
    crop_stage TEXT NOT NULL CHECK (crop_stage IN ('seedling', 'flowering', 'fruiting')),
    source_type source_type_code NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (greenhouse_id, zone_code)
);

CREATE TABLE device (
    id TEXT PRIMARY KEY,
    zone_id TEXT NOT NULL REFERENCES zone(id) ON DELETE RESTRICT,
    device_code TEXT NOT NULL,
    device_type TEXT NOT NULL CHECK (device_type IN ('sensor')),
    metric TEXT NOT NULL CHECK (
        metric IN ('air_temperature', 'air_humidity', 'soil_moisture', 'soil_ph', 'co2', 'light')
    ),
    unit TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('online', 'offline', 'maintenance')),
    source_type source_type_code NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (zone_id, device_code),
    UNIQUE (zone_id, metric)
);

CREATE TABLE sensor_reading (
    id BIGSERIAL PRIMARY KEY,
    device_id TEXT NOT NULL REFERENCES device(id) ON DELETE RESTRICT,
    observed_at TIMESTAMPTZ NOT NULL,
    value NUMERIC(14, 3),
    quality_flag quality_flag_code NOT NULL,
    source_type source_type_code NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (device_id, observed_at),
    CHECK (
        (quality_flag IN ('missing', 'device_offline') AND value IS NULL)
        OR
        (quality_flag IN ('valid', 'outlier', 'conflict') AND value IS NOT NULL)
    )
);

CREATE TABLE camera (
    id TEXT PRIMARY KEY,
    zone_id TEXT NOT NULL REFERENCES zone(id) ON DELETE RESTRICT,
    camera_code TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('online', 'offline', 'maintenance')),
    source_type source_type_code NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (zone_id, camera_code)
);

CREATE TABLE image_record (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    camera_id TEXT REFERENCES camera(id) ON DELETE RESTRICT,
    external_id TEXT NOT NULL UNIQUE,
    sha256 CHAR(64) NOT NULL UNIQUE,
    storage_path TEXT NOT NULL,
    captured_at TIMESTAMPTZ,
    original_label TEXT,
    caption TEXT,
    license TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_version TEXT NOT NULL,
    source_type source_type_code NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (sha256 ~ '^[0-9a-f]{64}$')
);

CREATE TABLE vision_model (
    id TEXT PRIMARY KEY,
    model_name TEXT NOT NULL,
    version TEXT NOT NULL,
    runtime TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (model_name, version)
);

CREATE TABLE vision_run (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    image_id UUID NOT NULL REFERENCES image_record(id) ON DELETE RESTRICT,
    model_id TEXT NOT NULL REFERENCES vision_model(id) ON DELETE RESTRICT,
    status TEXT NOT NULL CHECK (status IN ('queued', 'running', 'succeeded', 'failed')),
    observation JSONB NOT NULL DEFAULT '[]'::jsonb,
    confidence NUMERIC(5, 4),
    limitations TEXT,
    error_message TEXT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    source_type source_type_code NOT NULL DEFAULT 'derived',
    CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
    CHECK (status <> 'succeeded' OR (completed_at IS NOT NULL AND confidence IS NOT NULL))
);

CREATE TABLE agronomic_event (
    id TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    zone_id TEXT NOT NULL REFERENCES zone(id) ON DELETE RESTRICT,
    event_type TEXT NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL,
    raw_text TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    corrects_event_id TEXT REFERENCES agronomic_event(id) ON DELETE RESTRICT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'superseded')),
    source_type source_type_code NOT NULL,
    created_by UUID REFERENCES app_user(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (corrects_event_id IS NULL OR corrects_event_id <> id)
);

CREATE TABLE knowledge_document (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    license TEXT NOT NULL,
    version TEXT NOT NULL,
    source_type source_type_code NOT NULL DEFAULT 'public',
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE knowledge_chunk (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id TEXT NOT NULL REFERENCES knowledge_document(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL CHECK (chunk_index >= 0),
    section TEXT NOT NULL,
    content TEXT NOT NULL,
    search_tokens TEXT NOT NULL,
    embedding JSONB,
    UNIQUE (document_id, chunk_index)
);

CREATE TABLE ai_session (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    zone_id TEXT NOT NULL REFERENCES zone(id) ON DELETE RESTRICT,
    user_id UUID REFERENCES app_user(id) ON DELETE SET NULL,
    question TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('running', 'completed', 'failed')),
    model_id TEXT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE ai_turn (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES ai_session(id) ON DELETE CASCADE,
    turn_index INTEGER NOT NULL CHECK (turn_index >= 0),
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'tool')),
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (session_id, turn_index)
);

CREATE TABLE tool_call (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    turn_id UUID NOT NULL REFERENCES ai_turn(id) ON DELETE CASCADE,
    tool_name TEXT NOT NULL,
    arguments JSONB NOT NULL DEFAULT '{}'::jsonb,
    result JSONB,
    status TEXT NOT NULL CHECK (status IN ('requested', 'succeeded', 'failed', 'rejected')),
    duration_ms INTEGER CHECK (duration_ms IS NULL OR duration_ms >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE evidence_record (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES ai_session(id) ON DELETE CASCADE,
    zone_id TEXT NOT NULL REFERENCES zone(id) ON DELETE RESTRICT,
    audit_version INTEGER NOT NULL CHECK (audit_version >= 1),
    status TEXT NOT NULL CHECK (
        status IN ('sufficient', 'insufficient_evidence', 'conflicting_evidence', 'blocked', 'superseded')
    ),
    confidence NUMERIC(5, 4) CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
    recommendation TEXT NOT NULL,
    sensor_facts JSONB NOT NULL DEFAULT '[]'::jsonb,
    vision_facts JSONB NOT NULL DEFAULT '[]'::jsonb,
    knowledge_citations JSONB NOT NULL DEFAULT '[]'::jsonb,
    farm_events JSONB NOT NULL DEFAULT '[]'::jsonb,
    risk_facts JSONB NOT NULL DEFAULT '[]'::jsonb,
    missing_evidence JSONB NOT NULL DEFAULT '[]'::jsonb,
    conflicting_evidence JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (session_id, audit_version)
);

CREATE TABLE evidence_link (
    id BIGSERIAL PRIMARY KEY,
    evidence_id UUID NOT NULL REFERENCES evidence_record(id) ON DELETE CASCADE,
    evidence_type TEXT NOT NULL CHECK (
        evidence_type IN ('sensor', 'image', 'knowledge', 'farm_event', 'risk')
    ),
    reference_id TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (evidence_id, evidence_type, reference_id)
);

CREATE TABLE alert (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    zone_id TEXT NOT NULL REFERENCES zone(id) ON DELETE RESTRICT,
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('info', 'warning', 'critical')),
    status TEXT NOT NULL CHECK (status IN ('open', 'acknowledged', 'resolved')),
    opened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    CHECK (status <> 'resolved' OR resolved_at IS NOT NULL)
);

CREATE TABLE action_request (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    zone_id TEXT NOT NULL REFERENCES zone(id) ON DELETE RESTRICT,
    evidence_id UUID REFERENCES evidence_record(id) ON DELETE SET NULL,
    requested_by UUID NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    device_type TEXT NOT NULL CHECK (device_type IN ('fan', 'vent', 'shade', 'dehumidifier')),
    action TEXT NOT NULL CHECK (action IN ('on', 'off', 'open', 'close')),
    target NUMERIC(10, 2),
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes BETWEEN 1 AND 120),
    status action_status_code NOT NULL DEFAULT 'proposed',
    approved_by UUID REFERENCES app_user(id) ON DELETE RESTRICT,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (
        (status IN ('approved', 'simulated', 'succeeded', 'failed') AND approved_by IS NOT NULL AND approved_at IS NOT NULL)
        OR status NOT IN ('approved', 'simulated', 'succeeded', 'failed')
    )
);

CREATE TABLE action_execution (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id UUID NOT NULL UNIQUE REFERENCES action_request(id) ON DELETE RESTRICT,
    mode TEXT NOT NULL CHECK (mode = 'simulation'),
    accepted BOOLEAN NOT NULL,
    expected_effects JSONB NOT NULL DEFAULT '[]'::jsonb,
    risk_flags JSONB NOT NULL DEFAULT '[]'::jsonb,
    result_note TEXT,
    executed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE import_batch (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_name TEXT NOT NULL,
    file_sha256 CHAR(64) NOT NULL,
    source_type source_type_code NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('running', 'completed', 'failed')),
    input_rows INTEGER NOT NULL DEFAULT 0 CHECK (input_rows >= 0),
    inserted_rows INTEGER NOT NULL DEFAULT 0 CHECK (inserted_rows >= 0),
    duplicate_rows INTEGER NOT NULL DEFAULT 0 CHECK (duplicate_rows >= 0),
    rejected_rows INTEGER NOT NULL DEFAULT 0 CHECK (rejected_rows >= 0),
    counts JSONB NOT NULL DEFAULT '{}'::jsonb,
    error_message TEXT,
    imported_by UUID REFERENCES app_user(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    UNIQUE (file_name, file_sha256)
);

CREATE TABLE audit_log (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES app_user(id) ON DELETE SET NULL,
    action_type TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE OR REPLACE FUNCTION validate_sensor_reading()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    device_metric TEXT;
BEGIN
    SELECT metric INTO device_metric FROM device WHERE id = NEW.device_id;
    IF device_metric IS NULL THEN
        RAISE EXCEPTION 'Unknown device %', NEW.device_id USING ERRCODE = '23503';
    END IF;

    IF NEW.value IS NOT NULL THEN
        IF device_metric = 'air_temperature' AND NEW.value NOT BETWEEN 0 AND 60 THEN
            RAISE EXCEPTION 'air_temperature out of range' USING ERRCODE = '23514';
        ELSIF device_metric IN ('air_humidity', 'soil_moisture') AND NEW.value NOT BETWEEN 0 AND 100 THEN
            RAISE EXCEPTION 'percentage metric out of range' USING ERRCODE = '23514';
        ELSIF device_metric = 'soil_ph' AND NEW.value NOT BETWEEN 3 AND 10 THEN
            RAISE EXCEPTION 'soil_ph out of range' USING ERRCODE = '23514';
        ELSIF device_metric = 'co2' AND NEW.value NOT BETWEEN 200 AND 3000 THEN
            RAISE EXCEPTION 'co2 out of range' USING ERRCODE = '23514';
        ELSIF device_metric = 'light' AND NEW.value NOT BETWEEN 0 AND 150000 THEN
            RAISE EXCEPTION 'light out of range' USING ERRCODE = '23514';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER sensor_reading_validate
BEFORE INSERT OR UPDATE ON sensor_reading
FOR EACH ROW EXECUTE FUNCTION validate_sensor_reading();

CREATE OR REPLACE FUNCTION version_agronomic_correction()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    original_zone TEXT;
    original_version INTEGER;
BEGIN
    IF NEW.corrects_event_id IS NULL THEN
        RETURN NEW;
    END IF;

    SELECT zone_id, version
      INTO original_zone, original_version
      FROM agronomic_event
     WHERE id = NEW.corrects_event_id
     FOR UPDATE;

    IF original_zone IS NULL THEN
        RAISE EXCEPTION 'Corrected event does not exist' USING ERRCODE = '23503';
    END IF;
    IF NEW.zone_id <> original_zone THEN
        RAISE EXCEPTION 'Correction must stay in the original zone' USING ERRCODE = '23514';
    END IF;
    IF NEW.version <> original_version + 1 THEN
        RAISE EXCEPTION 'Correction version must be original version + 1' USING ERRCODE = '23514';
    END IF;

    UPDATE agronomic_event
       SET status = 'superseded'
     WHERE id = NEW.corrects_event_id;
    RETURN NEW;
END;
$$;

CREATE TRIGGER agronomic_event_version
BEFORE INSERT ON agronomic_event
FOR EACH ROW EXECUTE FUNCTION version_agronomic_correction();

CREATE OR REPLACE FUNCTION enforce_action_transition()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.status <> 'proposed' THEN
            RAISE EXCEPTION 'New action requests must start as proposed' USING ERRCODE = '23514';
        END IF;
        RETURN NEW;
    END IF;

    IF OLD.status = NEW.status THEN
        RETURN NEW;
    END IF;
    IF NOT (
        (OLD.status = 'proposed' AND NEW.status IN ('validated', 'rejected'))
        OR (OLD.status = 'validated' AND NEW.status IN ('approved', 'rejected'))
        OR (OLD.status = 'approved' AND NEW.status IN ('simulated', 'failed'))
        OR (OLD.status = 'simulated' AND NEW.status IN ('succeeded', 'failed'))
    ) THEN
        RAISE EXCEPTION 'Illegal action transition % -> %', OLD.status, NEW.status
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER action_request_transition
BEFORE INSERT OR UPDATE OF status ON action_request
FOR EACH ROW EXECUTE FUNCTION enforce_action_transition();

CREATE OR REPLACE FUNCTION validate_action_execution()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    request_status TEXT;
BEGIN
    SELECT status INTO request_status
      FROM action_request
     WHERE id = NEW.request_id
     FOR SHARE;

    IF request_status NOT IN ('approved', 'simulated') THEN
        RAISE EXCEPTION 'Action % has not been approved for simulation', NEW.request_id
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER action_execution_validate
BEFORE INSERT ON action_execution
FOR EACH ROW EXECUTE FUNCTION validate_action_execution();

COMMIT;
