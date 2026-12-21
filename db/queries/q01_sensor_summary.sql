WITH target_zone AS (
    SELECT 'zone-east-north'::text AS zone_id
),
target_window AS (
    SELECT
        TIMESTAMPTZ '2026-10-31 00:00:00+08' AS start_at,
        TIMESTAMPTZ '2026-11-01 23:55:00+08' AS end_at
)
SELECT
    d.metric,
    d.unit,
    COUNT(*) AS total_readings,
    COUNT(*) FILTER (WHERE sr.quality_flag = 'valid') AS valid_readings,
    ROUND(AVG(sr.value) FILTER (WHERE sr.quality_flag = 'valid'), 3) AS mean_value,
    MIN(sr.value) FILTER (WHERE sr.quality_flag = 'valid') AS min_value,
    MAX(sr.value) FILTER (WHERE sr.quality_flag = 'valid') AS max_value
FROM sensor_reading AS sr
JOIN device AS d ON d.id = sr.device_id
JOIN target_zone AS tz ON tz.zone_id = d.zone_id
CROSS JOIN target_window AS tw
WHERE sr.observed_at BETWEEN tw.start_at AND tw.end_at
GROUP BY d.metric, d.unit
ORDER BY d.metric;
