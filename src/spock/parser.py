import json
import re
from typing import TypeVar, Generic, Type, Callable, Optional, Tuple, Any

from pydantic import BaseModel, ValidationError

from .exceptions import (
    SpockExtractionError,
    SpockValidationError,
    SpockRetryLimitExceeded,
)

T = TypeVar("T", bound=BaseModel)


class SpockParser(Generic[T]):
    """
    A robust LLM reasoning output parser that extracts reasoning traces (e.g. `<think>` blocks),
    validates structured JSON against a Pydantic schema, and loops using autonomous self-correction
    on validation failures.
    """

    THINK_PATTERN = re.compile(r"<think>(.*?)</think>", re.DOTALL)
    MARKDOWN_JSON_PATTERN = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)

    def __init__(self, model_class: Type[T]):
        self.model_class = model_class

    def extract_think_block(self, text: str) -> Tuple[Optional[str], str]:
        """
        Extracts the reasoning block (if present) and returns (reasoning, remaining_text).
        Handles unclosed </think> tags gracefully.
        """
        match = self.THINK_PATTERN.search(text)
        if match:
            reasoning = match.group(1).strip()
            clean_text = self.THINK_PATTERN.sub("", text).strip()
            return reasoning, clean_text

        open_tag = "<think>"
        idx = text.find(open_tag)
        if idx != -1:
            reasoning_start = text.find(open_tag) + len(open_tag)
            json_start = text.find("```json", reasoning_start)
            if json_start == -1:
                json_start = text.find("{", reasoning_start)

            if json_start != -1:
                reasoning = text[reasoning_start:json_start].strip()
                clean_text = text[json_start:].strip()
                return reasoning, clean_text
            else:
                reasoning = text[reasoning_start:].strip()
                return reasoning, ""

        return None, text.strip()

    def extract_json_block(self, text: str) -> str:
        """
        Extracts JSON from Markdown wrapped blocks if present.
        """
        match = self.MARKDOWN_JSON_PATTERN.search(text)
        if match:
            return match.group(1).strip()

        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return text[start : end + 1]

        return text.strip()

    def parse(self, text: str) -> Tuple[T, Optional[str]]:
        """
        Parses raw LLM output into reasoning string and validated Pydantic model.
        """
        reasoning, clean_text = self.extract_think_block(text)
        json_text = self.extract_json_block(clean_text)

        if not json_text:
            raise SpockExtractionError("No JSON payload found in the response.")

        try:
            data_dict = json.loads(json_text)
        except json.JSONDecodeError as e:
            raise SpockValidationError(f"Invalid JSON format: {e}")

        try:
            validated_model = self.model_class.model_validate(data_dict)
            return validated_model, reasoning
        except ValidationError as e:
            raise SpockValidationError(str(e))

    def parse_and_validate(
        self,
        llm_callable: Callable[[list[dict[str, Any]]], str],
        messages: list[dict[str, Any]],
        max_retries: int = 3,
    ) -> Tuple[T, Optional[str]]:
        """
        Executes the LLM via `llm_callable`, attempts to parse the result,
        and uses auto-correction by feeding validation errors back to the LLM.
        """
        for attempt in range(max_retries + 1):
            raw_response = llm_callable(messages)

            try:
                messages.append({"role": "assistant", "content": raw_response})
                return self.parse(raw_response)
            except (SpockExtractionError, SpockValidationError) as e:
                if attempt == max_retries:
                    raise SpockRetryLimitExceeded(
                        f"Failed to generate valid output after {max_retries} retries. "
                        f"Last error: {e}"
                    )

                error_feedback = (
                    f"Your output was invalid. Please fix the following error and try again:\n"
                    f"{e}\n\n"
                    f"Ensure you return valid JSON conforming to the requested schema."
                )
                messages.append({"role": "user", "content": error_feedback})

        raise SpockRetryLimitExceeded("Execution flow escaped retry loop unexpectedly.")
