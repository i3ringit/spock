class SpockError(Exception):
    """Base exception for all Spock-related errors."""

    pass


class SpockExtractionError(SpockError):
    """Raised when parsing or extracting `<think>` tags fails."""

    pass


class SpockValidationError(SpockError):
    """Raised when JSON parsing or Pydantic validation fails."""

    pass


class SpockRetryLimitExceeded(SpockError):
    """Raised when the maximum number of LLM retries is exceeded."""

    pass
