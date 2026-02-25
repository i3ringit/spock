# spock
**Structured Parsing &amp; Output Control Kernel**

A Pydantic-driven output controller for reasoning models (DeepSeek, QwQ, etc.)
that extracts chain-of-thought `<think>` tags and enforces strictly typed JSON
with autonomous self-correction retry loops.

---

## Features

* 🧠 **Think-tag extraction** — strips `<think>…</think>` blocks before parsing
* 📐 **Pydantic enforcement** — validates every response against your schema
* 🔁 **Self-correction loop** — on failure, feeds the error back to the model
  and retries automatically
* 🪶 **Zero boilerplate** — one class, one method, one result

---

## Installation

```bash
pip install spock-llm
```

---

## Quick start

```python
from pydantic import BaseModel
from spock import OutputController

# 1. Define your output schema
class MovieReview(BaseModel):
    title: str
    rating: float  # 0–10
    summary: str

# 2. Wrap your model call (any function: str → str)
def my_llm(prompt: str) -> str:
    # e.g. call DeepSeek, OpenAI, Ollama, …
    ...

# 3. Create the controller
ctrl = OutputController(model_fn=my_llm, max_retries=3)

# 4. Run — get back typed output + optional chain-of-thought
think, review = ctrl.run(
    "Review the film 'Inception' in JSON.",
    MovieReview,
)

print(think)           # chain-of-thought reasoning (or None)
print(review.title)    # "Inception"
print(review.rating)   # 9.2
print(review.summary)  # "A mind-bending thriller …"
```

### Bring your own system prompt

```python
think, review = ctrl.run(
    "Review 'Inception'.",
    MovieReview,
    system_prompt="You are a film critic. Reply only with JSON.",
)
```

---

## How it works

```
User prompt
    │
    ▼
┌─────────────────────────────┐
│  Schema-aware system prompt │  (auto-generated or custom)
└────────────┬────────────────┘
             │
             ▼
       ┌───────────┐
       │  model_fn │  ← your LLM callable
       └─────┬─────┘
             │  raw text response
             ▼
    ┌──────────────────┐
    │ extract_think()  │  strips <think>…</think>
    └────────┬─────────┘
             │
             ▼
    ┌──────────────────┐
    │  extract_json()  │  handles fences, prose, bare JSON
    └────────┬─────────┘
             │
             ▼
    ┌──────────────────┐
    │ Pydantic.validate│  strictly typed result
    └────────┬─────────┘
             │  ValidationError / ParseError?
             │        │
             │        └─── append error feedback → retry (≤ max_retries)
             │
             ▼
    (think_content, YourModel)
```

---

## API reference

### `OutputController(model_fn, max_retries=3)`

| Parameter | Type | Description |
|-----------|------|-------------|
| `model_fn` | `Callable[[str], str]` | Your LLM wrapper |
| `max_retries` | `int` | Max self-correction attempts (≥ 1) |

#### `.run(prompt, schema, system_prompt=None) → (think, instance)`

Runs the full pipeline with retries.

#### `.parse(response, schema) → (think, instance)`

Parse a single raw response string without calling the model.

### `ParseError`

Raised when no JSON can be found in the model response after all retries.

---

## License

MIT
