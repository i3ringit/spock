import json
from typing import TypeVar, Type, Optional, Tuple, Any
from pydantic import BaseModel, ValidationError

T = TypeVar('T', bound=BaseModel)

class OutputControlKernel:
    """
    Core kernel for extracting and validating structured output from LLMs.
    """
    
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries

    def parse_and_validate(self, llm_response: str, schema: Type[T]) -> Tuple[Optional[T], Optional[str]]:
        """
        Takes raw LLM text, attempts to extract JSON, and validates it against the Pydantic schema.
        Returns (ValidatedObject, None) on success.
        Returns (None, ErrorMessage) on failure.
        """
        # TODO: Implement <think> tag extraction before JSON parsing
        # (To be implemented by OpenClaw Programmer)
        
        try:
            # Assuming the LLM was prompted to return a JSON object.
            # In a full implementation, we might need regex to find JSON blocks.
            response_data = json.loads(llm_response)
            
            # Validate against the strict Pydantic model
            validated_data = schema(**response_data)
            return validated_data, None
            
        except json.JSONDecodeError as e:
            error_msg = f"Failed to parse JSON from response. Error: {str(e)}"
            return None, error_msg
            
        except ValidationError as e:
            # Pydantic provides very detailed error messages about which fields failed
            error_msg = f"Output failed schema validation. Correct these errors and try again:\n{e.json()}"
            return None, error_msg

    # TODO: Implement generate_with_retry loop
    # (To be implemented by OpenClaw Programmer)
