EXPLAIN (ANALYZE, BUFFERS)
SELECT d.metric, COUNT(*), AVG(sr.value)
FROM sensor_reading AS sr
JOIN device AS d ON d.id = sr.device_id
WHERE d.zone_id = 'zone-east-north'
  AND sr.observed_at >= TIMESTAMPTZ '2026-10-31 00:00:00+08'
  AND sr.observed_at < TIMESTAMPTZ '2026-11-02 00:00:00+08'
GROUP BY d.metric
ORDER BY d.metric;
