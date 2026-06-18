# Healthcare Assistant — Workflow (n8n orchestrated)

The **default workflow engine is n8n**. Streamlit and the FastAPI `/chat` endpoint call the n8n webhook; n8n runs each agent step by calling the Python API in sequence.

Set `WORKFLOW_ENGINE=direct` in `.env` to bypass n8n and run CrewAI in-process (legacy path).

---

## 1. n8n orchestration (default)

```mermaid
flowchart LR
    subgraph Client["Clients"]
        UI["Streamlit app.py"]
        API["FastAPI POST /chat"]
    end

    subgraph N8N["n8n workflow"]
        WH["Webhook<br/>/webhook/healthcare-chat"]
        E["Emergency Scan"]
        H["History Digest"]
        S1["Symptom Analyzer"]
        S2["Medical Knowledge"]
        S3["Recommendation"]
        S4["Monitoring"]
        ASM["Assemble Response"]
        RSP["Respond to Webhook"]
        WH --> E --> H --> S1 --> S2 --> S3 --> S4 --> ASM --> RSP
    end

    subgraph PyAPI["Python API :8000"]
        EP1["/workflow/emergency-scan"]
        EP2["/workflow/history-digest"]
        EP3["/workflow/step/*"]
        DB[(SQLite)]
    end

    UI --> LC["healthcare_runnable"]
    API --> LC
    LC -->|WORKFLOW_ENGINE=n8n| WH
    E --> EP1
    H --> EP2
    S1 --> EP3
    S2 --> EP3
    S3 --> EP3
    S4 --> EP3
    EP3 --> DB
    RSP --> LC
    LC --> UI
    LC --> API
```

---

## 2. n8n node → API mapping

| n8n node | HTTP endpoint | Agent / purpose |
|----------|---------------|-----------------|
| Emergency Scan | `POST /workflow/emergency-scan` | Regex emergency pre-scan |
| History Digest | `POST /workflow/history-digest` | Load prior visits from SQLite |
| Symptom Analyzer | `POST /workflow/step/symptom-analyzer` | CrewAI Symptom Analyzer |
| Medical Knowledge | `POST /workflow/step/medical-knowledge` | CrewAI Medical Knowledge |
| Recommendation | `POST /workflow/step/recommendation` | CrewAI Recommendation |
| Monitoring | `POST /workflow/step/monitoring` | CrewAI Monitoring + save record |
| Assemble Response | Code node | Prepend emergency banner |
| Respond to Webhook | — | Return JSON to client |

Workflow file: `n8n/healthcare_assistant_workflow.json`

---

## 3. Request flow (example)

**1. User sends symptoms in Streamlit**

**2. `healthcare_runnable` POSTs to n8n:**

```json
{
  "user_id": 1,
  "message": "Fever, headache, sore throat, body pain",
  "llm_provider": "groq",
  "session_id": null
}
```

**3. n8n runs steps sequentially** (each step calls Python API with outputs from prior steps).

**4. n8n returns:**

```json
{
  "reply_markdown": "...",
  "emergency_detected": false,
  "emergency_message": "",
  "record_id": 42,
  "workflow": "n8n"
}
```

---

## 4. Setup n8n

### Docker (recommended)

```powershell
cd C:\HealthcareAssis
copy .env.example .env
# Add GROQ_API_KEY
docker compose up -d
```

1. Open http://localhost:5678
2. Import `n8n/healthcare_assistant_workflow.json`
3. **Activate** the workflow

### Local n8n + local API

```powershell
# Terminal 1 — API
python main.py api

# Terminal 2 — n8n (if installed via npm/npx)
npx n8n
```

Import workflow, set HTTP node URLs to `http://localhost:8000`, activate workflow.

`.env`:

```
WORKFLOW_ENGINE=n8n
N8N_WEBHOOK_URL=http://localhost:5678/webhook/healthcare-chat
```

---

## 5. Direct mode (no n8n)

```env
WORKFLOW_ENGINE=direct
```

`healthcare_runnable` calls `run_healthcare_crew()` in-process (single CrewAI sequential crew).

---

## 6. LangChain layer

`services/langchain_workflow.py` routes by `WORKFLOW_ENGINE`:

- `n8n` → `invoke_n8n_workflow()` → n8n webhook
- `direct` → `run_healthcare_crew()` → CrewAI in Python

Used by both Streamlit and FastAPI.

---

## 7. File map

| File | Role |
|------|------|
| `n8n/healthcare_assistant_workflow.json` | Importable n8n workflow |
| `n8n/README.md` | Import & test instructions |
| `api/workflow_router.py` | Step endpoints for n8n HTTP nodes |
| `services/workflow_steps.py` | One CrewAI agent per step |
| `services/n8n_client.py` | Calls n8n webhook from Python |
| `services/langchain_workflow.py` | n8n vs direct routing |
| `docker-compose.yml` | API + n8n stack |
| `config.py` | `WORKFLOW_ENGINE`, `N8N_WEBHOOK_URL` |

---

## 8. Safety (unchanged)

- Emergency regex scan runs **before** agents (first n8n step).
- Agents instructed: no diagnosis, no dosing, escalate emergencies.
- Emergency banner prepended in n8n **Assemble Response** code node.
- Disclaimer in every final report section.
