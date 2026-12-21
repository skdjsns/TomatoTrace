SELECT
    ir.id AS image_id,
    ir.original_label,
    ir.captured_at,
    lvr.model_id,
    lvr.status,
    lvr.observation,
    lvr.confidence
FROM image_record AS ir
LEFT JOIN v_latest_vision_run AS lvr ON lvr.image_id = ir.id
ORDER BY ir.captured_at DESC NULLS LAST, ir.id
LIMIT 20;
