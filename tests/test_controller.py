"""Tests for spock.controller.OutputController."""

import json

import pytest
from pydantic import BaseModel, ValidationError

from spock import OutputController, ParseError


# ---------------------------------------------------------------------------
# Shared fixtures / helpers
# ---------------------------------------------------------------------------


class Answer(BaseModel):
    value: int
    explanation: str


def make_fn(*responses: str):
    """Return a callable that yields *responses* in order."""
    responses_list = list(responses)
    calls = []

    def fn(prompt: str) -> str:
        calls.append(prompt)
        return responses_list[len(calls) - 1]

    fn.calls = calls  # type: ignore[attr-defined]
    return fn


# ---------------------------------------------------------------------------
# OutputController.__init__
# ---------------------------------------------------------------------------


class TestInit:
    def test_default_max_retries(self):
        ctrl = OutputController(model_fn=lambda p: "")
        assert ctrl.max_retries == 3

    def test_custom_max_retries(self):
        ctrl = OutputController(model_fn=lambda p: "", max_retries=5)
        assert ctrl.max_retries == 5

    def test_invalid_max_retries(self):
        with pytest.raises(ValueError):
            OutputController(model_fn=lambda p: "", max_retries=0)


# ---------------------------------------------------------------------------
# OutputController.parse
# ---------------------------------------------------------------------------


class TestParse:
    def setup_method(self):
        self.ctrl = OutputController(model_fn=lambda p: "")

    def test_parse_plain_json(self):
        response = '{"value": 7, "explanation": "seven"}'
        think, result = self.ctrl.parse(response, Answer)
        assert think is None
        assert result.value == 7
        assert result.explanation == "seven"

    def test_parse_with_think_tag(self):
        response = (
            "<think>Let me compute.</think>"
            '{"value": 4, "explanation": "two plus two"}'
        )
        think, result = self.ctrl.parse(response, Answer)
        assert think == "Let me compute."
        assert result.value == 4

    def test_parse_raises_parse_error_when_no_json(self):
        with pytest.raises(ParseError):
            self.ctrl.parse("There is no JSON here.", Answer)

    def test_parse_raises_validation_error_on_schema_mismatch(self):
        with pytest.raises(ValidationError):
            # 'value' should be int, not string
            self.ctrl.parse('{"value": "not-an-int", "explanation": "x"}', Answer)

    def test_parse_fenced_json(self):
        response = "```json\n{\"value\": 1, \"explanation\": \"one\"}\n```"
        _, result = self.ctrl.parse(response, Answer)
        assert result.value == 1


# ---------------------------------------------------------------------------
# OutputController.run — success paths
# ---------------------------------------------------------------------------


class TestRunSuccess:
    def test_succeeds_on_first_attempt(self):
        fn = make_fn('{"value": 3, "explanation": "three"}')
        ctrl = OutputController(model_fn=fn)
        think, result = ctrl.run("What is 1+2?", Answer)
        assert result.value == 3
        assert len(fn.calls) == 1

    def test_think_tag_returned(self):
        fn = make_fn(
            "<think>thinking…</think>"
            '{"value": 10, "explanation": "ten"}'
        )
        ctrl = OutputController(model_fn=fn)
        think, result = ctrl.run("prompt", Answer)
        assert think == "thinking…"
        assert result.value == 10

    def test_custom_system_prompt_prepended(self):
        fn = make_fn('{"value": 0, "explanation": "zero"}')
        ctrl = OutputController(model_fn=fn)
        ctrl.run("user prompt", Answer, system_prompt="CUSTOM SYS")
        assert fn.calls[0].startswith("CUSTOM SYS")

    def test_default_system_prompt_contains_schema(self):
        fn = make_fn('{"value": 5, "explanation": "five"}')
        ctrl = OutputController(model_fn=fn)
        ctrl.run("user prompt", Answer)
        assert "value" in fn.calls[0]
        assert "explanation" in fn.calls[0]


# ---------------------------------------------------------------------------
# OutputController.run — self-correction retry loop
# ---------------------------------------------------------------------------


class TestRunRetries:
    def test_retries_on_parse_error_then_succeeds(self):
        fn = make_fn(
            "oops no json",  # attempt 1 → ParseError
            '{"value": 99, "explanation": "done"}',  # attempt 2 → success
        )
        ctrl = OutputController(model_fn=fn, max_retries=3)
        _, result = ctrl.run("prompt", Answer)
        assert result.value == 99
        assert len(fn.calls) == 2

    def test_retries_on_validation_error_then_succeeds(self):
        fn = make_fn(
            '{"value": "wrong_type", "explanation": "bad"}',  # ValidationError
            '{"value": 1, "explanation": "good"}',
        )
        ctrl = OutputController(model_fn=fn, max_retries=3)
        _, result = ctrl.run("prompt", Answer)
        assert result.value == 1

    def test_error_feedback_appended_to_prompt(self):
        fn = make_fn(
            "no json",
            '{"value": 2, "explanation": "two"}',
        )
        ctrl = OutputController(model_fn=fn, max_retries=3)
        ctrl.run("original prompt", Answer)
        # Second call's prompt should include the first bad response
        assert "no json" in fn.calls[1]
        assert "Error" in fn.calls[1]

    def test_raises_after_max_retries_exceeded(self):
        fn = make_fn("bad", "bad", "bad")
        ctrl = OutputController(model_fn=fn, max_retries=3)
        with pytest.raises(ParseError):
            ctrl.run("prompt", Answer)
        assert len(fn.calls) == 3

    def test_raises_validation_error_after_max_retries(self):
        bad = '{"value": "not-int", "explanation": "x"}'
        fn = make_fn(bad, bad, bad)
        ctrl = OutputController(model_fn=fn, max_retries=3)
        with pytest.raises(ValidationError):
            ctrl.run("prompt", Answer)

    def test_max_retries_one_no_retry(self):
        fn = make_fn("no json")
        ctrl = OutputController(model_fn=fn, max_retries=1)
        with pytest.raises(ParseError):
            ctrl.run("prompt", Answer)
        assert len(fn.calls) == 1
