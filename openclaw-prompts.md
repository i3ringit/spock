# OpenClaw Programmer Prompts for SPOCK

This repository is designed to be built autonomously by OpenClaw. Provide these exact prompts to the OpenClaw Programmer agent.

## Goal: Build Structured Parsing & Output Control Kernel (SPOCK)

### Prompt 1: Think Tag Extractor
> "We are building \`spock\`, a library to control the output format of reasoning models (like DeepSeek R1).
> 1. Look at \`src/spock/kernel.py\`.
> 2. Create a utility module \`src/spock/extractor.py\`.
> 3. Implement a function \`extract_think_tags(text: str) -> (str, str)\` that uses regex to find any content wrapped in \`<think>...</think>\` tags. It should return a tuple of \`(chain_of_thought, remaining_content)\`.
> 4. Modify \`OutputControlKernel.parse_and_validate\` in \`kernel.py\` to use this extractor *before* attempting to parse the JSON, so the JSON parser doesn't crash on the reasoning traces.
> 5. Add tests in \`tests/test_extractor.py\` to verify it cleanly separates reasoning tags from JSON data."

### Prompt 2: Autonomous Self-Correction Loop
> "We need to build the retry mechanism that feeds Pydantic validation errors back to the LLM.
> 1. In \`src/spock/kernel.py\`, implement the \`generate_with_retry(prompt: str, schema: Type[BaseModel], llm_callable)\` method.
> 2. The method should loop up to \`self.max_retries\` times.
> 3. Call \`llm_callable\` to get raw text.
> 4. Pass the text to \`self.parse_and_validate(text, schema)\`.
> 5. If it returns a validation error string, append that error string to the message history: 'Your last response failed validation. Please fix these errors: [error_str]'.
> 6. Loop and call the LLM again. If it succeeds, return the validated Pydantic object and the extracted \`<think>\` trace.
> 7. If it runs out of retries, raise a \`SpockRetryExhaustedError\`.
> 8. Add tests in \`tests/test_retry.py\` using a mock LLM callable that intentionally fails Pydantic validation on the first JSON payload but succeeds on the second try when given the error feedback."
