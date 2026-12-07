from datetime import datetime
from typing import Final, Literal

import pytest

import litellm
from litellm.litellm_core_utils.litellm_logging import Logging
from litellm.types.utils import ImageObject, ImageResponse, ImageUsage, ImageUsageInputTokensDetails
from litellm.types.videos.main import VideoObject


@pytest.mark.parametrize(
    ("call_type", "model", "response"),
    [
        (
            "image_generation",
            "gpt-image-2.5-flare",
            ImageResponse(
                data=[ImageObject(b64_json="image")],
                usage=ImageUsage(
                    input_tokens=100,
                    output_tokens=5000,
                    total_tokens=5100,
                    input_tokens_details=ImageUsageInputTokensDetails(text_tokens=100, image_tokens=0),
                ),
            ),
        ),
        (
            "create_video",
            "sora-2",
            VideoObject(id="video", object="video", status="completed", usage={"provider_reported_cost_usd": 0.31}),
        ),
    ],
)
def test_media_cost_discounts_then_applies_margin(
    monkeypatch: pytest.MonkeyPatch,
    call_type: Literal["image_generation", "create_video"],
    model: str,
    response: ImageResponse | VideoObject,
) -> None:
    raw: Final = litellm.completion_cost(
        model=model, custom_llm_provider="openai", completion_response=response, call_type=call_type
    )
    assert raw > 0
    monkeypatch.setattr(litellm, "cost_discount_config", {"openai": 0.1})
    monkeypatch.setattr(litellm, "cost_margin_config", {"openai": 0.2})
    logging_obj: Final = Logging(
        model=model,
        messages=[],
        stream=False,
        call_type=call_type,
        start_time=datetime(2026, 1, 1),
        litellm_call_id="media-cost",
        function_id="media-cost",
    )
    for logger in (None, logging_obj):
        billed = litellm.completion_cost(
            model=model,
            custom_llm_provider="openai",
            completion_response=response,
            call_type=call_type,
            litellm_logging_obj=logger,
        )
        assert billed == pytest.approx(raw * 0.9 * 1.2)
    receipt: Final = logging_obj.cost_breakdown
    assert receipt is not None
    assert receipt["total_cost"] == pytest.approx(raw * 0.9 * 1.2)
    assert receipt["original_cost"] == pytest.approx(raw)
    assert receipt["discount_amount"] == pytest.approx(raw * 0.1)
    assert receipt["margin_total_amount"] == pytest.approx(raw * 0.9 * 0.2)
