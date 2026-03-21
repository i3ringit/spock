<div align="center">
  <img src="logo.png" alt="SPOCK Logo" width="300" />
</div>

<br />

# SPOCK
**Structured Parsing & Output Control Kernel**

A robust, Pydantic-driven output controller designed specifically for reasoning-based modern LLMs (like DeepSeek R1). SPOCK flawlessly separates dense chain-of-thought traces from structured JSON payloads, enforces strict schema validation, and hosts an autonomous retry loop that automatically corrects output hallucinations.

## Key Features

- **`<think>` Tag Extraction**: Safely extracts and isolates reasoning traces for independent logging without breaking target JSON parsing.
- **Robust Markdown Parsing**: Automatically handles conversational filler and accurately extracts nested ` ```json ` output blocks returned by conversational LLMs.
- **Strict Pydantic Enforcement**: Evaluates parsed JSON directly against your strictly-typed Pydantic schemas.
- **Autonomous Self-Correction**: Implements a configurable `generate_with_retry` loop that intercepts `ValidationError`s and automatically feeds them back to the LLM as prompting hints for recovery.
- **Infinite Loop Protection**: Implements hard bounds via the `SpockRetryLimitExceeded` exception to prevent Denial of Wallet (DoW) scenarios.

## Installation

Assuming you are using `uv`:

```bash
uv add spock
```

Or via standard `pip`:

```bash
pip install spock
```

## Quick Start

### 1. Define Your Schema

Use Pydantic to tightly control your required operational data formats:

```python
from pydantic import BaseModel

class RationaleSummary(BaseModel):
    confidence: float
    decision: str
    key_factors: list[str]
```

### 2. Initialize the Kernel

```python
from spock.kernel import OutputControlKernel
from .your_schema import RationaleSummary

# Define a kernel instance with your desired max retry bounds
kernel = OutputControlKernel(max_retries=3)
```

### 3. Execute Control Flow

#### Manual Single-Pass Parsing (Extract & Validate)
If you already possess a raw LLM output string containing `<think>` segments and JSON, cleanly parse it:

```python
validated_data, error_or_reasoning = kernel.parse_and_validate(llm_response_text, RationaleSummary)

if validated_data:
    print(f"Structured Payload: {validated_data.model_dump()}")
    print(f"Model Reasoning: {error_or_reasoning}")
else:
    print(f"Validation Failed with trace: {error_or_reasoning}")
```

#### Autonomous Validation Loop (Full Extraction)
To allow SPOCK to autonomously handle fixing LLM output, wrap your LLM execution in a generic callable. If the model hallucinates formatting, SPOCK appends the exact Pydantic schema error trace as a new `user` message and commands the model to correct itself.

```python
def execute_llm(messages: list[dict]) -> str:
    # Example generic execution wrapper for any LLM SDK
    response = completion(model="deepseek/deepseek-r1", messages=messages)
    return response.choices[0].message.content

messages = [{"role": "user", "content": "Analyze the log data and format the response following the exact schema."}]

# Will automatically execute the LLM, evaluate the JSON, and seamlessly loop upon failures
validated_data, reasoning_trace = kernel.generate_with_retry(
    llm_callable=execute_llm,
    messages=messages,
    schema=RationaleSummary
)

print("Execution finalized beautifully!")
```

## Architecture & Security

SPOCK strictly relies on `pydantic>=2.0` and the Python standard library. It natively mitigates unsafe `eval()` executions and strictly scopes string data transformations utilizing regex block matching prior to engaging the robust standard `json.loads` parser. 
