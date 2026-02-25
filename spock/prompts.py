"""System-prompt helpers for structured JSON output."""

import json
from typing import Type

from pydantic import BaseModel


def build_system_prompt(schema: Type[BaseModel]) -> str:
    """Return a system prompt that constrains model output to *schema*.

    The prompt instructs the model to:

    * Respond **only** with a JSON object that satisfies the provided schema.
    * Optionally wrap reasoning inside ``<think>…</think>`` tags **before** the
      JSON — the controller will strip those automatically.

    Args:
        schema: Pydantic model class whose JSON schema defines the expected
            output structure.

    Returns:
        A ready-to-use system prompt string.
    """
    schema_json = json.dumps(schema.model_json_schema(), indent=2)
    return (
        "You are a structured-output assistant.\n"
        "You MAY reason inside <think>...</think> tags before your answer.\n"
        "After any reasoning, respond with ONLY a valid JSON object that "
        "satisfies the schema below — no prose, no markdown fences.\n\n"
        f"Schema:\n{schema_json}"
    )
