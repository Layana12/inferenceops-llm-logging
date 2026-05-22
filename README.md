# InferenceOps

InferenceOps is a lightweight inference logging and ingestion system for LLM applications. It includes a multi-turn chatbot, a provider wrapper around model calls, near real-time inference logging, PostgreSQL storage, conversation management, PII redaction, and an operations dashboard for latency, throughput, token usage, and errors.

## Demo

- Live application: https://wrapped-textile-jefferson-helicopter.trycloudflare.com
- API health: https://beings-email-supports-roy.trycloudflare.com/health
- API docs: https://beings-email-supports-roy.trycloudflare.com/docs

The demo link is public and can be opened by reviewers without running the project on their machine. The links above are backed by a temporary public tunnel for assignment review; production deployment notes are included below for a permanent server/domain setup.

## Features

- Multi-turn chatbot with short conversation context
- Conversation list, resume, and cancel flows
- LLM wrapper that captures model, provider, latency, token usage, timestamps, status, errors, session ID, and input/output previews
- Ingestion API with validation, normalization, and PII redaction
- PostgreSQL schema for conversations, messages, inference logs, and inference events
- Dashboard for request volume, average latency, p95 latency, errors, model breakdown, and token usage
- Docker Compose one-command local setup
- Multi-provider router for OpenAI, DeepSeek, Grok, and Gemini
- Graceful provider fallback when a configured model is unavailable or rate-limited

## Tech Stack

- Frontend: React, Vite, Recharts, Lucide icons
- Backend: FastAPI, SQLAlchemy, Pydantic
- Database: PostgreSQL
- Queue-ready component: Redis
- LLM provider: OpenAI-compatible wrapper with local fallback

## Local Setup

```bash
cp .env.example .env
```

Add your model key to `.env`:

```bash
OPENAI_API_KEY=your_key_here
```

To try another provider, set `DEFAULT_PROVIDER=deepseek`, `DEFAULT_PROVIDER=grok`, or `DEFAULT_PROVIDER=gemini`, configure the matching API key, and choose the provider's model name in `DEFAULT_MODEL`.

Gemini example:

```bash
DEFAULT_PROVIDER=gemini
DEFAULT_MODEL=gemini-2.5-flash
GEMINI_API_KEY=your_key_here
```

Run the full stack:

```bash
docker compose up --build
```

To also run the optional Redis ingestion worker:

```bash
docker compose --profile worker up --build
```

When running the stack yourself, Docker exposes the frontend on port `5173` and the backend on port `8000` on your machine.

The app also has a fallback response path so the ingestion, dashboard, and conversation flows remain testable if a provider key is missing or rate-limited.

## Public Deployment

The project includes production deployment files for a public server:

```text
docker-compose.prod.yml
deploy/Caddyfile
.env.production.example
docs/DEPLOYMENT.md
```

For a public demo, deploy it to a VPS, point a domain and API subdomain to the server, then run:

```bash
cp .env.production.example .env
docker compose -f docker-compose.prod.yml up --build -d
```

Full deployment steps are in `docs/DEPLOYMENT.md`.

## Architecture Overview

```text
React UI
  -> FastAPI chat endpoint
  -> conversation/message persistence
  -> LLM provider wrapper
  -> inference metadata capture
  -> ingestion/persistence layer
  -> PostgreSQL
  -> metrics APIs
  -> dashboard
```

The LLM wrapper is the control point. It measures request duration, captures token usage when available, builds input/output previews, records status or error details, and writes an inference log. The ingestion route accepts the same payload shape, so external services can send logs to the platform without going through the chat endpoint.

## API Endpoints

```text
POST /api/chat
POST /api/chat/stream
GET  /api/conversations
GET  /api/conversations/{conversation_id}
POST /api/conversations/{conversation_id}/cancel
POST /api/ingest/inference-log
GET  /api/metrics/summary
GET  /api/metrics/timeseries
GET  /api/metrics/models
```

## Schema Design

`conversations` stores the session-level state. `chat_messages` stores user and assistant messages separately from logs so product data and observability data can evolve independently.

`inference_logs` stores one row per model request. It includes provider, model, status, latency, token usage, timestamps, error message, and redacted previews.

`inference_events` is an append-friendly event table. In a larger system it would hold stream chunks, retry attempts, queue events, guardrail results, and routing decisions.

Indexes are applied to common lookup dimensions such as conversation ID, status, provider, model, and timestamps.

## Logging Strategy

The logging path is best-effort from the chat flow. A failed observability write should not break a successful user response. The wrapper records success and error paths symmetrically so failed model calls still appear in the dashboard.

PII redaction is applied before previews and error messages are stored. The current redactor masks emails, phone numbers, long numbers, and secret-like tokens.

## Ingestion Flow

1. Client sends a message from the React UI.
2. Backend creates or resumes a conversation.
3. User message is stored.
4. Recent messages are loaded as short context.
5. The LLM wrapper calls the selected provider.
6. The wrapper records timing, token usage, status, previews, and errors.
7. The log is validated and persisted.
8. Assistant message is stored and returned.
9. Dashboard APIs aggregate from `inference_logs`.

## Scaling Considerations

- Move ingestion writes to Redis Streams, Kafka, or another durable queue.
- Run ingestion workers separately from chat API workers.
- Batch insert high-volume logs.
- Partition `inference_logs` by time for large deployments.
- Add dead-letter handling for malformed or repeatedly failing events.
- Add Prometheus metrics for API latency, queue depth, and worker lag.
- Add provider-level circuit breakers and adaptive routing.
- Store full prompts and outputs in encrypted object storage only when needed; keep DB previews short.

## Failure Handling Assumptions

- Provider errors are captured in `inference_logs` with status `error`.
- Cancelled conversations reject new messages and remain visible in the UI.
- Logging failures are swallowed after rollback so the chat response path is not coupled to observability availability.
- If no API key is configured or a provider is rate-limited, a fallback response path keeps the demo functional.
- Streaming endpoint is present as a foundation; production usage should add stream-completion logging and disconnect detection.

## Tradeoffs

- SQLAlchemy `create_all` is used for speed in this assignment. Production should use Alembic migrations.
- Redis worker scaffolding is included for event-based ingestion, while the default chat path persists directly for simpler local review.
- Dashboard metrics query PostgreSQL directly. A high-volume version should pre-aggregate or export metrics to Prometheus.
- The provider abstraction is intentionally thin. It keeps the code easy to reason about while leaving room for Anthropic and Gemini adapters.

## Improvements With More Time

- Add Alembic migrations and seed data.
- Add Redis Streams worker with retries and a dead-letter queue.
- Add OpenTelemetry traces across chat, provider, ingestion, and database writes.
- Add proper streaming token accounting.
- Add native provider adapters for Anthropic and Gemini.
- Add authentication and tenant isolation.
- Add Kubernetes deployment with autoscaling and managed secrets.
- Add load tests for sustained inference logging volume.

## Demo Checklist

For submission screenshots or a Loom recording, show:

- Chat response appearing in the chat workspace
- Conversation list
- Resuming an older conversation
- Cancelling a conversation
- Dashboard after several model requests
- API docs at `/docs`
