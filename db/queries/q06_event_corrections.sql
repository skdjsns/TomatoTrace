SELECT
    original.id AS original_event_id,
    original.event_type AS original_type,
    original.status AS original_status,
    correction.id AS correction_event_id,
    correction.event_type AS corrected_type,
    correction.version AS correction_version,
    original.occurred_at AS original_time,
    correction.occurred_at AS correction_time
FROM agronomic_event AS original
JOIN agronomic_event AS correction ON correction.corrects_event_id = original.id
ORDER BY correction.occurred_at DESC;
