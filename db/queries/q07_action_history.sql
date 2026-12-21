SELECT
    aq.zone_name,
    aq.device_type,
    aq.action,
    aq.duration_minutes,
    aq.status,
    aq.created_at,
    aq.approved_at,
    aq.executed_at
FROM v_action_queue AS aq
ORDER BY aq.created_at DESC
LIMIT 50;
