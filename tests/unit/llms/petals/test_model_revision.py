import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Final
from unittest.mock import Mock, patch

import pytest

from litellm.llms.petals.common_utils import PetalsError
from litellm.llms.petals.completion import handler
from litellm.types.utils import ModelResponse


def run_completion(model: str, params: dict[str, object]) -> ModelResponse:
    return handler.completion(
        model=model,
        messages=[{"role": "user", "content": "hello"}],
        api_base=None,
        model_response=ModelResponse(),
        print_verbose=print,
        encoding=Mock(encode=Mock(return_value=[1])),
        logging_obj=Mock(),
        optional_params=params,
    )


@pytest.mark.parametrize("revision", [None, "main", "v1.0", 12])
def test_remote_custom_model_requires_a_commit(revision: object):
    with pytest.raises(PetalsError, match="full Hugging Face commit SHA"):
        run_completion("custom/model", {"revision": revision})


@pytest.mark.parametrize("source", ["default", "custom", "directory"])
def test_loader_uses_one_snapshot_and_only_passes_generation_params(source: str, tmp_path: Path):
    explicit: Final = "a" * 40
    model: Final = {"custom": "custom/model", "directory": str(tmp_path), "default": "petals-team/StableBeluga2"}[
        source
    ]
    params: Final[dict[str, object]] = {"max_new_tokens": 2, **({"revision": explicit} if source == "custom" else {})}
    tokenizer: Final = Mock(return_value={"input_ids": [1]}, decode=Mock(return_value="hello"))
    tokenizer_loader: Final = Mock(from_pretrained=Mock(return_value=tokenizer))
    generator: Final = Mock(generate=Mock(return_value=[[1]]))
    model_loader: Final = Mock(from_pretrained=Mock(return_value=generator))
    petals: Final = ModuleType("petals")
    transformers: Final = ModuleType("transformers")
    with (
        patch.dict(sys.modules, {"petals": petals, "transformers": transformers}),
        patch.object(petals, "AutoDistributedModelForCausalLM", model_loader, create=True),
        patch.object(transformers, "AutoTokenizer", tokenizer_loader, create=True),
    ):
        assert run_completion(model, params).choices[0].message.content == "hello"

    revision: Final = tokenizer_loader.from_pretrained.call_args.kwargs["revision"]
    if source == "directory":
        assert revision is None
    elif source == "custom":
        assert revision == explicit
    else:
        assert re.fullmatch(r"[a-f0-9]{40}", revision)
    model_loader.from_pretrained.assert_called_once_with(model, revision=revision)
    generator.generate.assert_called_once_with([1], max_new_tokens=2)
