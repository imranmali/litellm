import json
from typing import Final, Literal

import click
from pydantic import ConfigDict, TypeAdapter, ValidationError, with_config
from typing_extensions import TypedDict


@with_config(ConfigDict(extra="forbid", strict=True))
class TextMessage(TypedDict):
    role: Literal["developer", "system", "user", "assistant"]
    content: str


_TEXT_MESSAGES: Final = TypeAdapter(list[TextMessage])


@click.command("cost-estimate")
@click.option("--model", required=True, help="Model name from the LiteLLM pricing catalog.")
@click.option("--input-tokens", type=click.IntRange(min=0), help="Known prompt token count.")
@click.option("--input-text", help="Text to tokenize locally.")
@click.option("--messages", help="JSON array of text chat messages to tokenize locally.")
@click.option("--output-tokens", type=click.IntRange(min=0), default=0, show_default=True)
@click.option("--json", "as_json", is_flag=True, help="Print JSON for use in scripts.")
def cost_estimate(
    model: str,
    input_tokens: int | None,
    input_text: str | None,
    messages: str | None,
    output_tokens: int,
    as_json: bool,
) -> None:
    """Estimate standard text completion costs in USD without running inference."""
    if sum(value is not None for value in (input_tokens, input_text, messages)) != 1:
        raise click.UsageError("Provide exactly one of --input-tokens, --input-text, or --messages.")

    from litellm import cost_per_token, token_counter
    from litellm.exceptions import ModelNotMappedError
    from litellm.utils import get_model_info_helper

    try:
        info: Final = get_model_info_helper(model=model, catalog_only=True, preserve_unset_costs=True)
    except ModelNotMappedError:
        raise click.ClickException(f"No pricing catalog entry found for {model!r}.") from None
    if (
        info.get("mode") not in {"chat", "completion"}
        or info.get("input_cost_per_token") is None
        or info.get("output_cost_per_token") is None
    ):
        raise click.ClickException(f"{model!r} does not have standard text completion token pricing.")

    if messages is not None:
        try:
            parsed_messages: Final = _TEXT_MESSAGES.validate_json(messages)
        except ValidationError:
            raise click.BadParameter(
                "Expected a JSON array of messages with a text role and content.", param_hint="--messages"
            ) from None
        prompt_tokens = token_counter(model=model, messages=parsed_messages)
    elif input_text is not None:
        prompt_tokens = token_counter(model=model, text=input_text)
    else:
        assert input_tokens is not None
        prompt_tokens = input_tokens

    input_cost, output_cost = cost_per_token(model=model, prompt_tokens=prompt_tokens, completion_tokens=output_tokens)
    total: Final = input_cost + output_cost
    if as_json:
        click.echo(
            json.dumps(
                {
                    "model": model,
                    "input_tokens": prompt_tokens,
                    "output_tokens": output_tokens,
                    "input_cost": input_cost,
                    "output_cost": output_cost,
                    "total_cost": total,
                }
            )
        )
        return

    click.echo(f"Model: {model}")
    click.echo(f"Input: {prompt_tokens:,} tokens (${input_cost:.8g})")
    click.echo(f"Output: {output_tokens:,} tokens (${output_cost:.8g})")
    click.echo(f"Estimated total: ${total:.8g}")
