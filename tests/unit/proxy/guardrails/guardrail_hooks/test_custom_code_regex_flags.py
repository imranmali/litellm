import re

import pytest

from litellm.proxy.guardrails.guardrail_hooks.custom_code import primitives
from litellm.proxy.guardrails.guardrail_hooks.custom_code.custom_code_guardrail import CustomCodeGuardrail


@pytest.mark.asyncio
async def test_custom_code_regex_replace_accepts_string_flags():
    guardrail = CustomCodeGuardrail(
        guardrail_name="rename",
        custom_code="""def apply_guardrail(inputs, request_data, input_type):
    return modify(texts=[regex_replace(text, "litellm", "gateway", flags="i") for text in inputs["texts"]])
""",
    )

    result = await guardrail.apply_guardrail(inputs={"texts": ["LiteLLM"]}, request_data={}, input_type="request")

    assert result["texts"] == ["gateway"]


@pytest.mark.parametrize("flags", ["im", re.I | re.M])
def test_custom_code_regex_flags_work_with_all_primitives(flags):
    assert primitives.regex_match("first\ntarget", "^TARGET", flags)
    assert primitives.regex_match_all("target", "TARGET", flags)
    assert primitives.regex_find_all("first\nTARGET", "^target", flags) == ["TARGET"]
    assert primitives.regex_replace("first\nTARGET", "^target", "last", flags) == "first\nlast"


@pytest.mark.parametrize("flags", ["q", "au"])
@pytest.mark.parametrize(
    "primitive,extra",
    [
        (primitives.regex_match, ()),
        (primitives.regex_match_all, ()),
        (primitives.regex_replace, ("redacted",)),
        (primitives.regex_find_all, ()),
    ],
)
def test_custom_code_invalid_flags_raise(primitive, extra, flags):
    with pytest.raises(ValueError):
        primitive("target", "target", *extra, flags=flags)
