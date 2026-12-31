# Module: ai

**Owns:** the assistant: `GET /v1/assistant` (is a model on?) and `POST /v1/assistant` (one question with the talk so far). ADR 0018.

| File | What |
|---|---|
| `services.py` | Uses local rules unless an eligible preview request explicitly selects the configured route |
| `rules.py`, `topics.py` | Finds the search, home, topic or page in Bangla, Banglish or English |
| `tools.py` | What the assistant can look up; the rules and the model use the same ones |
| `model.py` | The talk with a model: its rules, tool calls, and the structured fallback for numeric answers |
| `gemini.py`, `openai.py`, `wire.py` | How each company's API is spoken to, our daily limit, and the rest after a refusal |
| `facts.py` | The renting and site facts the model may use |
| `private.py` | Takes phone numbers and emails out before anything goes to a model |
| `reply.py` | The answer's shape |

The web writes the sentences for the rules' answers (`packages/i18n/messages/assistant.*.json`), so change a fact in both places. A new kind of question needs a pattern in `topics.py` and a test.

Conversation text is transient on the API. The results page records a filtered impression after it renders. Live mode uses local rules only. For synthetic preview data, set `ASSISTANT_PROVIDER` to `gemini`, `openai` or `gemini+openai`. The default is `rules`. A key alone cannot enable a provider. The client must opt into the advertised route per request. Only synthetic preview prompts are suitable for testing. The latest filtered question may leave FindSpace. Compare privacy terms and questions in the same Unicode form. Explicit identity and address terms stay local, including the common Bangla spellings covered by test_model. A pattern match cannot identify every name or informal address. History stays local. Sensitive patterns, invalid output, a cache outage or exhausted quota lead back to rules. Providers share a twelve-second budget and a daily quota. Use a shared atomic cache across processes. See [routing and privacy](../../../../docs/level-4.md#48--assistant-routing). Settings: `GEMINI_API_KEY`, `GEMINI_MODEL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `ASSISTANT_CALLS_PER_DAY`, `ASSISTANT_RATE`.

Django app. Boundary: other modules use it only through `services.py` and its domain events, never its models. See `apps/api/README.md` and `docs/MASTER_PLAN.md` §6.
