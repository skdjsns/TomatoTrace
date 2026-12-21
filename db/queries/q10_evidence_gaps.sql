WITH session_coverage AS (
    SELECT
        s.id AS session_id,
        s.zone_id,
        er.id AS evidence_id,
        er.status,
        jsonb_array_length(er.missing_evidence) AS missing_count,
        jsonb_array_length(er.conflicting_evidence) AS conflict_count
    FROM ai_session AS s
    LEFT JOIN evidence_record AS er ON er.session_id = s.id
)
SELECT
    sc.session_id,
    sc.zone_id,
    sc.evidence_id,
    sc.status,
    sc.missing_count,
    sc.conflict_count
FROM session_coverage AS sc
WHERE sc.evidence_id IS NULL
   OR sc.missing_count > 0
   OR sc.conflict_count > 0
ORDER BY sc.zone_id, sc.session_id;
