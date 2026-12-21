SELECT
    er.id AS evidence_id,
    er.session_id,
    er.audit_version,
    er.status,
    er.confidence,
    jsonb_array_length(er.sensor_facts) AS sensor_fact_count,
    jsonb_array_length(er.vision_facts) AS vision_fact_count,
    COUNT(el.id) AS explicit_link_count,
    string_agg(DISTINCT el.evidence_type, ', ' ORDER BY el.evidence_type) AS evidence_types
FROM evidence_record AS er
LEFT JOIN evidence_link AS el ON el.evidence_id = er.id
GROUP BY er.id
ORDER BY er.created_at DESC
LIMIT 20;
