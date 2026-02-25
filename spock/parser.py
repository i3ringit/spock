"""Parse <think> tags and extract JSON from reasoning model responses."""

import json
import re
from typing import Any, Optional


def extract_think(text: str) -> tuple[Optional[str], str]:
    """Extract the first ``<think>...</think>`` block from *text*.

    Args:
        text: Raw model response that may contain a ``<think>`` block.

    Returns:
        A two-tuple ``(think_content, remainder)`` where *think_content* is the
        text inside the tags (stripped) or ``None`` when no tag is found, and
        *remainder* is the rest of the response with the tag block removed.
    """
    match = re.search(r"<think>(.*?)</think>", text, re.DOTALL)
    if match:
        think_content = match.group(1).strip()
        remainder = text[: match.start()] + text[match.end() :]
        return think_content, remainder.strip()
    return None, text.strip()


def extract_json(text: str) -> Optional[Any]:
    """Extract a JSON value from *text*.

    Tries, in order:

    1. A fenced ````json … ```` (or bare ```` ``` … ```` ```) block.
    2. The first ``{…}`` or ``[…]`` substring that parses as valid JSON.
    3. The entire *text* if it is itself valid JSON.

    Args:
        text: Text that may contain a JSON value.

    Returns:
        The parsed Python object, or ``None`` if no valid JSON was found.
    """
    # 1. Fenced code block
    code_block = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if code_block:
        try:
            return json.loads(code_block.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 2. First JSON object or array
    for pattern in (r"\{[\s\S]*\}", r"\[[\s\S]*\]"):
        match = re.search(pattern, text)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass

    # 3. Entire text
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        return None
