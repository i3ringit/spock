"""Tests for spock.parser."""

import pytest

from spock.parser import extract_json, extract_think


# ---------------------------------------------------------------------------
# extract_think
# ---------------------------------------------------------------------------


class TestExtractThink:
    def test_no_think_tag_returns_none_and_original(self):
        text = "Hello, world!"
        think, remainder = extract_think(text)
        assert think is None
        assert remainder == "Hello, world!"

    def test_think_tag_extracted(self):
        text = "<think>I should reason carefully.</think>The answer is 42."
        think, remainder = extract_think(text)
        assert think == "I should reason carefully."
        assert remainder == "The answer is 42."

    def test_multiline_think_tag(self):
        text = "<think>\nLine one\nLine two\n</think>\n{}"
        think, remainder = extract_think(text)
        assert "Line one" in think
        assert "Line two" in think
        assert remainder == "{}"

    def test_think_content_is_stripped(self):
        text = "<think>  lots of spaces  </think>result"
        think, _ = extract_think(text)
        assert think == "lots of spaces"

    def test_only_first_think_block_extracted(self):
        text = "<think>first</think>middle<think>second</think>end"
        think, remainder = extract_think(text)
        assert think == "first"
        assert "middle" in remainder
        assert "<think>second</think>" in remainder

    def test_empty_think_tag(self):
        text = "<think></think>answer"
        think, remainder = extract_think(text)
        assert think == ""
        assert remainder == "answer"


# ---------------------------------------------------------------------------
# extract_json
# ---------------------------------------------------------------------------


class TestExtractJson:
    def test_plain_json_object(self):
        result = extract_json('{"key": "value"}')
        assert result == {"key": "value"}

    def test_plain_json_array(self):
        result = extract_json('[1, 2, 3]')
        assert result == [1, 2, 3]

    def test_fenced_json_block(self):
        text = "Here is the answer:\n```json\n{\"x\": 1}\n```"
        result = extract_json(text)
        assert result == {"x": 1}

    def test_bare_fenced_block(self):
        text = "```\n{\"a\": true}\n```"
        result = extract_json(text)
        assert result == {"a": True}

    def test_json_embedded_in_prose(self):
        text = 'The result is {"score": 9} as computed.'
        result = extract_json(text)
        assert result == {"score": 9}

    def test_no_json_returns_none(self):
        result = extract_json("No JSON here at all.")
        assert result is None

    def test_nested_json(self):
        text = '{"outer": {"inner": [1, 2]}}'
        result = extract_json(text)
        assert result == {"outer": {"inner": [1, 2]}}

    def test_integer_json(self):
        result = extract_json("42")
        assert result == 42

    def test_invalid_json_embedded_returns_none(self):
        result = extract_json("{not valid json}")
        assert result is None
