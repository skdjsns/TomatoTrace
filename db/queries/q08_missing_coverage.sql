SELECT
    zone_id,
    device_id,
    metric,
    total_rows,
    missing_rows,
    offline_rows,
    outlier_rows,
    conflict_rows,
    ROUND(
        100.0 * (total_rows - missing_rows - offline_rows) / NULLIF(total_rows, 0),
        2
    ) AS availability_percent
FROM v_sensor_quality_summary
WHERE missing_rows + offline_rows + outlier_rows + conflict_rows > 0
ORDER BY (missing_rows + offline_rows + outlier_rows + conflict_rows) DESC, device_id;
