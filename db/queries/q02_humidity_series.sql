SELECT
    sr.observed_at,
    sr.value AS humidity_percent,
    sr.quality_flag
FROM sensor_reading AS sr
JOIN device AS d ON d.id = sr.device_id
WHERE d.zone_id = 'zone-east-north'
  AND d.metric = 'air_humidity'
  AND sr.observed_at >= TIMESTAMPTZ '2026-10-27 00:00:00+08'
  AND sr.observed_at < TIMESTAMPTZ '2026-10-29 00:00:00+08'
ORDER BY sr.observed_at
LIMIT 50;
