import json
import re
from typing import TypeVar, Type, Optional, Tuple, Callable, Any
from pydantic import BaseModel, ValidationError
from .exceptions import SpockRetryLimitExceeded

T = TypeVar("T", bound=BaseModel)


class OutputControlKernel:
    """
    Core kernel for extracting and validating structured output from LLMs.
    """

    THINK_PATTERN = re.compile(r"<think>(.*?)</think>", re.DOTALL)
    MARKDOWN_JSON_PATTERN = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)

    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries

    def extract_think_block(self, text: str) -> Tuple[Optional[str], str]:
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
                return text[reasoning_start:].strip(), ""

        return None, text.strip()

    def extract_json_block(self, text: str) -> str:
        match = self.MARKDOWN_JSON_PATTERN.search(text)
        if match:
            return match.group(1).strip()
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return text[start : end + 1]
        return text.strip()

    def parse_and_validate(
        self, llm_response: str, schema: Type[T]
    ) -> Tuple[Optional[T], Optional[str]]:
        reasoning, clean_text = self.extract_think_block(llm_response)
        json_text = self.extract_json_block(clean_text)

        if not json_text:
            return None, "No JSON payload found in the response."

        try:
            data_dict = json.loads(json_text)
            validated_data = schema(**data_dict)
            return validated_data, reasoning
        except json.JSONDecodeError as e:
            return None, f"Invalid JSON format: {e}"
        except ValidationError as e:
            return (
                None,
                f"Output failed schema validation. Correct these errors and try again:\n{e.json()}",
            )

    def generate_with_retry(
        self,
        llm_callable: Callable[[list[dict[str, Any]]], str],
        messages: list[dict[str, Any]],
        schema: Type[T],
    ) -> Tuple[T, Optional[str]]:
        for attempt in range(self.max_retries + 1):
            raw_response = llm_callable(messages)

            validated_data, error_or_reasoning = self.parse_and_validate(
                raw_response, schema
            )
            if validated_data is not None:
                return validated_data, error_or_reasoning

            # It's an error
            if attempt == self.max_retries:
                raise SpockRetryLimitExceeded(
                    f"Failed after {self.max_retries} retries. Last error: {error_or_reasoning}"
                )

            error_feedback = f"Your output was invalid:\n{error_or_reasoning}\nEnsure you return valid JSON."
            messages.append({"role": "assistant", "content": raw_response})
            messages.append({"role": "user", "content": error_feedback})

        raise SpockRetryLimitExceeded("Execution flow escaped retry loop unexpectedly.")
