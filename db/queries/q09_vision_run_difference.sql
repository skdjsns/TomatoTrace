SELECT
    left_run.image_id,
    left_run.model_id AS left_model,
    right_run.model_id AS right_model,
    left_run.confidence AS left_confidence,
    right_run.confidence AS right_confidence,
    left_run.observation AS left_observation,
    right_run.observation AS right_observation
FROM vision_run AS left_run
JOIN vision_run AS right_run ON right_run.image_id = left_run.image_id
WHERE left_run.status = 'succeeded'
  AND right_run.status = 'succeeded'
  AND left_run.id < right_run.id
ORDER BY left_run.image_id, left_run.started_at DESC
LIMIT 50;
