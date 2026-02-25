"""Pydantic-driven output controller for reasoning models."""

from __future__ import annotations

from typing import Callable, Optional, Type, TypeVar

from pydantic import BaseModel, ValidationError

from .parser import extract_json, extract_think
from .prompts import build_system_prompt

T = TypeVar("T", bound=BaseModel)


class ParseError(Exception):
    """Raised when a model response cannot be parsed into the target schema."""


class OutputController:
    """Enforce strictly typed output from an LLM with self-correction retries.

    The controller wraps any callable that accepts a prompt string and returns
    a raw text response.  On each call it:

    1. Sends the prompt (prefixed with a schema-aware system prompt).
    2. Strips ``<think>…</think>`` chain-of-thought blocks.
    3. Extracts and validates JSON against the supplied Pydantic model.
    4. On validation failure, appends the error as feedback and retries up to
       *max_retries* times (autonomous self-correction loop).

    Args:
        model_fn: Callable that takes a single prompt string and returns the
            model's raw text response.
        max_retries: Maximum number of self-correction attempts before raising.
            Must be ≥ 1.  Defaults to ``3``.

    Example::

        from spock import OutputController
        from pydantic import BaseModel

        class Answer(BaseModel):
            value: int
            explanation: str

        controller = OutputController(model_fn=my_llm_call)
        think, result = controller.run("What is 2 + 2?", Answer)
        print(result.value)        # 4
        print(result.explanation)  # "2 plus 2 equals 4."
    """

    def __init__(self, model_fn: Callable[[str], str], max_retries: int = 3) -> None:
        if max_retries < 1:
            raise ValueError("max_retries must be at least 1")
        self.model_fn = model_fn
        self.max_retries = max_retries

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def parse(self, response: str, schema: Type[T]) -> tuple[Optional[str], T]:
        """Parse a raw *response* string into a validated *schema* instance.

        Args:
            response: Raw text returned by the model.
            schema: Pydantic model class to validate against.

        Returns:
            ``(think_content, instance)`` where *think_content* is the text
            found inside ``<think>`` tags (or ``None``) and *instance* is the
            validated Pydantic object.

        Raises:
            ParseError: If no JSON can be extracted from the response.
            pydantic.ValidationError: If the JSON does not match *schema*.
        """
        think_content, remainder = extract_think(response)
        data = extract_json(remainder)
        if data is None:
            raise ParseError(
                f"No JSON found in model response.\nResponse was:\n{response}"
            )
        instance = schema.model_validate(data)
        return think_content, instance

    def run(
        self,
        prompt: str,
        schema: Type[T],
        system_prompt: Optional[str] = None,
    ) -> tuple[Optional[str], T]:
        """Run the model and return a validated *schema* instance.

        Sends *prompt* to the model, validates the response, and retries with
        error feedback up to *max_retries* times if validation fails.

        Args:
            prompt: The user-facing prompt to send to the model.
            schema: Pydantic model class that defines the expected output.
            system_prompt: Custom system prompt.  When ``None`` (default), a
                schema-aware prompt is generated automatically via
                :func:`~spock.prompts.build_system_prompt`.

        Returns:
            ``(think_content, instance)`` — see :meth:`parse`.

        Raises:
            ParseError: If the response cannot be parsed after all retries.
            pydantic.ValidationError: If the JSON fails schema validation after
                all retries.
        """
        sys_prompt = system_prompt or build_system_prompt(schema)
        full_prompt = f"{sys_prompt}\n\n{prompt}"

        last_exc: Exception = ParseError("No attempts made")
        for attempt in range(self.max_retries):
            response = self.model_fn(full_prompt)
            try:
                return self.parse(response, schema)
            except (ParseError, ValidationError) as exc:
                last_exc = exc
                if attempt < self.max_retries - 1:
                    full_prompt = (
                        f"{full_prompt}\n\n"
                        f"[Attempt {attempt + 1} response]\n{response}\n\n"
                        f"[Error]\n{exc}\n\n"
                        "Please correct the error above and output only valid "
                        "JSON matching the schema."
                    )

        raise last_exc
