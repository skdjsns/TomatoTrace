SELECT
    z.name AS zone_name,
    d.metric,
    sr.observed_at,
    sr.quality_flag,
    sr.value
FROM sensor_reading AS sr
JOIN device AS d ON d.id = sr.device_id
JOIN zone AS z ON z.id = d.zone_id
WHERE sr.quality_flag <> 'valid'
ORDER BY
    CASE sr.quality_flag
        WHEN 'device_offline' THEN 1
        WHEN 'conflict' THEN 2
        WHEN 'outlier' THEN 3
        ELSE 4
    END,
    sr.observed_at DESC
LIMIT 50;
