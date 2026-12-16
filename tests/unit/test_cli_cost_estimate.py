import json

import pytest
from click.testing import CliRunner

import litellm
from litellm.cli.cost_estimate import cost_estimate


@pytest.mark.parametrize(
    ("arguments", "expected_tokens"),
    [
        (["--input-tokens", "0"], 0),
        (["--input-tokens", "1000"], 1000),
        (["--input-text", "Hello, world!"], None),
        (["--messages", '[{"role":"user","content":"Hello, world!"}]'], None),
    ],
)
def test_estimates_standard_text_cost(arguments: list[str], expected_tokens: int | None) -> None:
    model = "gpt-4o"
    result = CliRunner().invoke(cost_estimate, ["--model", model, *arguments, "--output-tokens", "50", "--json"])

    assert result.exit_code == 0, result.output
    estimate = json.loads(result.output)
    if arguments[0] == "--input-text":
        expected_tokens = litellm.token_counter(model=model, text=arguments[1])
    elif arguments[0] == "--messages":
        expected_tokens = litellm.token_counter(model=model, messages=json.loads(arguments[1]))
    assert estimate["input_tokens"] == expected_tokens
    assert estimate["output_tokens"] == 50
    assert expected_tokens is not None
    input_cost, output_cost = litellm.cost_per_token(model, expected_tokens, 50)
    assert estimate["input_cost"] == pytest.approx(input_cost)
    assert estimate["output_cost"] == pytest.approx(output_cost)
    assert estimate["total_cost"] == pytest.approx(input_cost + output_cost)


@pytest.mark.parametrize(
    "arguments",
    [
        [],
        ["--input-tokens", "-1"],
        ["--input-tokens", "1", "--input-text", "hi"],
        ["--messages", "{invalid"],
        ["--messages", '[{"role":"user","content":[{"type":"image_url"}]}]'],
    ],
)
def test_rejects_invalid_input(arguments: list[str]) -> None:
    result = CliRunner().invoke(cost_estimate, ["--model", "gpt-4o", *arguments])

    assert result.exit_code == 2, result.output


@pytest.mark.parametrize(
    ("model", "message"),
    [
        ("this-model-does-not-exist", "No pricing catalog entry"),
        ("text-embedding-3-small", "does not have standard text completion token pricing"),
    ],
)
def test_rejects_unknown_or_unsupported_pricing(model: str, message: str) -> None:
    result = CliRunner().invoke(cost_estimate, ["--model", model, "--input-tokens", "10"])

    assert result.exit_code == 1, result.output
    assert message in result.output
