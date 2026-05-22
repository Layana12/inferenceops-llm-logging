# Architecture Notes

## Goal

The system demonstrates how an LLM application can collect inference telemetry without making the product flow brittle. The chat application is intentionally small, while the logging path is structured like a service boundary that can grow into a high-volume ingestion system.

## Components

```text
Frontend
  React app for chat, conversation management, and metrics

Backend API
  FastAPI service for chat, ingestion, conversation state, and dashboard metrics

LLM Wrapper
  Provider router that measures latency, captures token usage, and records success/error status

Storage
  PostgreSQL tables for conversations, messages, inference logs, and inference events

Queue Layer
  Redis included for the event-based ingestion path and future worker separation
```

## Ingestion Flow

1. A user sends a chat message.
2. The backend writes the user message to `chat_messages`.
3. The backend loads recent messages for short context.
4. The provider wrapper calls the selected model.
5. The wrapper captures:
   - conversation ID
   - provider
   - model
   - status
   - start and completion timestamps
   - latency
   - token usage
   - input and output previews
   - error message when applicable
6. The logging service validates and redacts the payload.
7. The processed inference log is stored in PostgreSQL.
8. A lightweight event row is also written for event-style observability.
9. Metrics endpoints aggregate from the stored logs.

## Logging Strategy

The application treats telemetry as best-effort. If model generation succeeds but log persistence fails, the user still receives the response. This avoids coupling the product path to the observability path.

Error logging follows the same path as success logging. Provider errors, timeouts, and unexpected failures are stored with `status = error`, latency, timestamps, and a redacted error message.

Input and output previews are intentionally bounded. Full prompts and completions can contain sensitive data, so the database stores short redacted previews rather than unbounded raw payloads.

## Schema Decisions

`conversations` owns session-level state such as title and status.

`chat_messages` stores the actual user and assistant messages. This keeps the product chat history separate from inference telemetry.

`inference_logs` stores one record per provider request. It is optimized for dashboard queries by provider, model, status, and time.

`inference_events` gives the system an event-shaped extension point for retries, stream chunks, queue acknowledgements, routing decisions, and future debugging data.

## Scaling Considerations

For higher volume, the synchronous persistence path should become:

```text
LLM wrapper -> Redis Streams/Kafka -> ingestion workers -> PostgreSQL/warehouse/metrics backend
```

Recommended production changes:

- Separate chat API workers from ingestion workers.
- Use Redis Streams or Kafka with consumer groups.
- Add retry policies and dead-letter queues.
- Batch database writes.
- Partition inference logs by day or week.
- Add read replicas or pre-aggregated metric tables for dashboards.
- Export service metrics to Prometheus.
- Add autoscaling based on request rate, queue lag, and latency.

## Failure Handling

- Provider failure: return a clear API error and store an error log.
- Ingestion failure: rollback the log write and keep the chat path alive where possible.
- Database failure: return service-level error from API routes that require persistence.
- Cancelled conversation: reject new messages and keep the cancelled session visible.
- Missing API key: use local fallback mode for demo continuity.

## Security And Privacy

The current implementation redacts common sensitive patterns before storing previews:

- email addresses
- phone numbers
- long account-like numbers
- secret-like tokens

Production hardening should add tenant isolation, authentication, encryption, audit logs, retention policies, and configurable prompt storage controls.
