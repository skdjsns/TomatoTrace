BEGIN;

CREATE VIEW v_latest_vision_run AS
SELECT DISTINCT ON (vr.image_id)
    vr.image_id,
    vr.id AS vision_run_id,
    vr.model_id,
    vr.status,
    vr.observation,
    vr.confidence,
    vr.completed_at
FROM vision_run AS vr
ORDER BY vr.image_id, vr.started_at DESC;

CREATE VIEW v_sensor_quality_summary AS
SELECT
    z.id AS zone_id,
    d.id AS device_id,
    d.metric,
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE sr.quality_flag = 'valid') AS valid_rows,
    COUNT(*) FILTER (WHERE sr.quality_flag = 'missing') AS missing_rows,
    COUNT(*) FILTER (WHERE sr.quality_flag = 'device_offline') AS offline_rows,
    COUNT(*) FILTER (WHERE sr.quality_flag = 'outlier') AS outlier_rows,
    COUNT(*) FILTER (WHERE sr.quality_flag = 'conflict') AS conflict_rows
FROM sensor_reading AS sr
JOIN device AS d ON d.id = sr.device_id
JOIN zone AS z ON z.id = d.zone_id
GROUP BY z.id, d.id, d.metric;

CREATE VIEW v_action_queue AS
SELECT
    ar.id,
    ar.zone_id,
    z.name AS zone_name,
    ar.device_type,
    ar.action,
    ar.duration_minutes,
    ar.status,
    ar.created_at,
    ar.approved_at,
    ae.id AS execution_id,
    ae.executed_at
FROM action_request AS ar
JOIN zone AS z ON z.id = ar.zone_id
LEFT JOIN action_execution AS ae ON ae.request_id = ar.id;

COMMIT;
