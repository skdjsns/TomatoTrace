from __future__ import annotations

from backend.vision_service import extract_json_object, normalize_result


def test_vision_json_is_parsed_and_scores_are_clamped() -> None:
    payload = extract_json_object(
        """```json
        {
          "observation": "mild chlorosis",
          "affected_ratio_estimate": 1.7,
          "confidence": -0.2,
          "quality": "acceptable",
          "limitations": "single image"
        }
        ```"""
    )
    result = normalize_result(payload)

    assert result["observation"] == ["mild chlorosis"]
    assert result["affected_ratio_estimate"] == 1.0
    assert result["confidence"] == 0.0
    assert result["limitations"] == ["single image"]
