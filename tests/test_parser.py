import pytest
from pydantic import BaseModel
from spock.parser import SpockParser
from spock.exceptions import SpockRetryLimitExceeded


class DummyModel(BaseModel):
    name: str
    value: int


@pytest.fixture
def parser():
    return SpockParser(DummyModel)


def test_perfect_output_no_think(parser):
    output = '{"name": "test", "value": 42}'
    model, reasoning = parser.parse(output)
    assert model.name == "test"
    assert model.value == 42
    assert reasoning is None


def test_perfect_output_with_think(parser):
    output = '<think>I need to return json</think>\n```json\n{"name": "test", "value": 42}\n```'
    model, reasoning = parser.parse(output)
    assert reasoning == "I need to return json"
    assert model.name == "test"
    assert model.value == 42


def test_unclosed_think_tag(parser):
    output = '<think>forgot to close\n{"name": "test", "value": 42}'
    model, reasoning = parser.parse(output)
    assert reasoning == "forgot to close"
    assert model.name == "test"


def test_retry_loop_success():
    parser = SpockParser(DummyModel)

    responses = ["invalid not json", '{"name": "fixed", "value": 100}']

    def llm_mock(messages):
        return responses.pop(0)

    model, reasoning = parser.parse_and_validate(
        llm_mock, [{"role": "user", "content": "prompt"}]
    )
    assert model.name == "fixed"
    assert model.value == 100


def test_retry_loop_failure():
    parser = SpockParser(DummyModel)

    def llm_mock(messages):
        return "always invalid"

    with pytest.raises(SpockRetryLimitExceeded):
        parser.parse_and_validate(
            llm_mock, [{"role": "user", "content": "prompt"}], max_retries=2
        )
