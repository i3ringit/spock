"""spock — Structured Parsing & Output Control Kernel."""

from .controller import OutputController, ParseError
from .parser import extract_json, extract_think
from .prompts import build_system_prompt

__all__ = [
    "OutputController",
    "ParseError",
    "extract_think",
    "extract_json",
    "build_system_prompt",
]
