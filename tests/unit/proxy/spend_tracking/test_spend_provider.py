import datetime
from datetime import timezone
from types import SimpleNamespace
from typing import Final
from unittest.mock import AsyncMock

import pytest

import litellm


def test_spend_provider_label_is_per_deployment_and_does_not_change_the_routing_provider() -> None:
    from litellm.proxy.spend_tracking.legacy_spend_log_rows import logging_payload
    from litellm.proxy.spend_tracking.rust_spend_log_rows import current_spend_log_row_input

    router: Final = litellm.Router(
        model_list=[
            {
                "model_name": "same-group",
                "litellm_params": {"model": "openai/gpt-4o", "api_base": f"https://{deployment_id}.example/v1"},
                "model_info": {"id": deployment_id, "spend_provider": label},
            }
            for deployment_id, label in (("named-a", "vendor-a"), ("named-b", "vendor-b"), ("unnamed", None))
        ]
    )
    at: Final = datetime.datetime(2026, 1, 1, tzinfo=timezone.utc)

    for deployment_id, label in (("named-a", "vendor-a"), ("named-b", "vendor-b"), ("unnamed", None)):
        params: Final = {
            "model": "gpt-4o",
            "custom_llm_provider": "openai",
            "response_cost": 0.125,
            "litellm_params": {"metadata": {"model_group": "same-group", "model_info": {"id": deployment_id}}},
        }
        logged: Final = logging_payload(params, None, at, at, router)
        assert logged["custom_llm_provider"] == (label or "openai")
        assert logged["model"] == "gpt-4o"
        assert logged["model_id"] == deployment_id
        assert logged["spend"] == 0.125
        native_input: Final = current_spend_log_row_input(params, None, at, at, router)
        assert native_input["spend_provider"] == label
        assert native_input["kwargs"]["custom_llm_provider"] == "openai"


@pytest.mark.asyncio
async def test_provider_breakdown_preserves_recorded_labels_after_a_deployment_is_removed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import litellm.proxy.proxy_server as ps
    from litellm.proxy._types import LitellmUserRoles, UserAPIKeyAuth
    from litellm.proxy.spend_tracking.spend_management_endpoints import get_global_spend_provider

    query_raw: Final = AsyncMock(
        return_value=[
            {"model_id": "deleted-deployment", "custom_llm_provider": "previous-vendor", "spend": 0.125},
            {"model_id": "deleted-deployment", "custom_llm_provider": "new-vendor", "spend": 0.25},
        ]
    )
    monkeypatch.setattr(ps, "prisma_client", SimpleNamespace(db=SimpleNamespace(query_raw=query_raw)))
    monkeypatch.setattr(ps, "llm_router", None)
    result: Final = await get_global_spend_provider(
        "2026-01-01", "2026-01-02", UserAPIKeyAuth(user_role=LitellmUserRoles.PROXY_ADMIN)
    )
    assert result == [{"provider": "previous-vendor", "spend": 0.125}, {"provider": "new-vendor", "spend": 0.25}]
