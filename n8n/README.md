# Import this workflow into n8n

1. Start services: `docker compose up -d` (or run n8n + API separately).
2. Open n8n: http://localhost:5678
3. **Workflows → Import from File** → select `healthcare_assistant_workflow.json`
4. **Activate** the workflow (toggle in top-right).

## Webhook URL

After activation, the production webhook URL is:

```
POST http://localhost:5678/webhook/healthcare-chat
```

Set this in `.env` as `N8N_WEBHOOK_URL`.

## Request body

```json
{
  "user_id": 1,
  "message": "Fever, headache, sore throat for 2 days",
  "llm_provider": "groq",
  "session_id": "optional"
}
```

## Pipeline (n8n nodes)

```
Webhook
  → Emergency Scan      POST /workflow/emergency-scan
  → History Digest      POST /workflow/history-digest
  → Symptom Analyzer    POST /workflow/step/symptom-analyzer
  → Medical Knowledge   POST /workflow/step/medical-knowledge
  → Recommendation      POST /workflow/step/recommendation
  → Monitoring          POST /workflow/step/monitoring
  → Assemble Response   (Code node — prepend emergency banner)
  → Respond to Webhook
```

## API base URL

Docker Compose sets `HEALTHCARE_API_URL=http://healthcare-api:8000` for n8n.

For local n8n (not Docker) calling API on host:

- Windows/Mac: set env `HEALTHCARE_API_URL=http://host.docker.internal:8000` on the n8n container, or edit each HTTP node URL to `http://localhost:8000`.

## Test with curl

```bash
curl -X POST http://localhost:5678/webhook/healthcare-chat \
  -H "Content-Type: application/json" \
  -d "{\"user_id\":1,\"message\":\"fever and headache\",\"llm_provider\":\"groq\"}"
```
