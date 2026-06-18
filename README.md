# AI Healthcare Assistant (CrewAI + n8n + LangChain + Groq)

This project is a **non-diagnostic**, educational health chat assistant. **n8n orchestrates the default workflow**: each agent step is an n8n HTTP node calling the Python API. Four **CrewAI agents** (symptom analysis, medical knowledge, recommendations, monitoring) run via **Groq** (or Ollama), wrapped in a **LangChain Runnable**, with visits stored in **SQLite**. Includes **Streamlit** UI and **FastAPI** chat API.

> **Important:** This software is **not** a substitute for professional medical advice, diagnosis, or treatment. It cannot detect all emergencies. If you believe you or someone else is experiencing a medical emergency, **call your local emergency number immediately**.

## Features

- **n8n workflow** (`n8n/healthcare_assistant_workflow.json`) — importable pipeline with Webhook → 4 agents → response
- Multi-agent **CrewAI** steps exposed as REST endpoints for n8n
- **Groq** / **Ollama** via CrewAI `LLM` + LiteLLM
- **LangChain** `RunnableLambda` routes UI/API through n8n (or `WORKFLOW_ENGINE=direct`)
- **Emergency keyword pre-scan**, SQLite health history, medicine reminders
- **Streamlit** UI + **FastAPI** (`POST /chat`, `POST /workflow/*`)
- **Docker Compose** stack: `healthcare-api` + `n8n`

## Project layout

```
n8n/healthcare_assistant_workflow.json  # Import into n8n (default orchestrator)
api/workflow_router.py                  # Step endpoints called by n8n
services/workflow_steps.py              # One CrewAI agent per step
services/n8n_client.py                  # Webhook client from Python
agents/definitions.py                   # CrewAI agent roles
tasks/definitions.py                    # CrewAI tasks (direct mode)
tools/health_tools.py                   # save_health_record tool
database/connection.py                  # SQLite bootstrap
database/health_store.py                # CRUD helpers
services/llm_factory.py                 # CrewAI LLM → Groq/Ollama
services/langchain_workflow.py          # n8n vs direct routing
services/crew_service.py                # Direct-mode crew kickoff
services/emergency_detector.py
auth/users.py                           # Register / verify
app.py                                  # Streamlit UI
main.py                                 # Launcher (ui | api)
chatbot_assistant_api.py                # FastAPI service
docker-compose.yml                      # API + n8n
config.py                               # pydantic-settings from .env
WORKFLOW.md                             # Full workflow documentation
requirements.txt
.env.example
```

## Setup

1. Create a virtual environment (recommended):

```powershell
cd C:\HealthcareAssis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Copy environment template and add your Groq key:

```powershell
copy .env.example .env
```

Edit `.env` and set `GROQ_API_KEY` from [Groq Console](https://console.groq.com/).

### Optional: use Ollama locally

This project keeps Groq as the default provider. To use Ollama without changing code, install Ollama, pull a chat model, and switch the provider in `.env`:

```powershell
ollama pull llama3.2
```

```env
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3.2
OLLAMA_BASE_URL=http://localhost:11434
```

Switch back to Groq anytime with:

```env
LLM_PROVIDER=groq
GROQ_API_KEY=your-groq-key
```

3. **Start with n8n (recommended):**

```powershell
docker compose up -d
```

Open http://localhost:5678 → **Import** `n8n/healthcare_assistant_workflow.json` → **Activate** workflow.

4. Or run locally without Docker:

```powershell
python main.py api
# In another terminal: npx n8n, then import & activate workflow
python main.py ui
```

5. Configure `.env`:

```
WORKFLOW_ENGINE=n8n
N8N_WEBHOOK_URL=http://localhost:5678/webhook/healthcare-chat
GROQ_API_KEY=your_key
```

Set `WORKFLOW_ENGINE=direct` to skip n8n and run CrewAI in-process.

6. Run the Streamlit UI:

```powershell
python main.py ui
```

7. Run the Chatbot Assistant API (FastAPI):

```powershell
python main.py api
```

Default URL: `http://127.0.0.1:8000` — OpenAPI docs at `/docs`. Workflow step endpoints are under `/workflow/*`.

See **WORKFLOW.md** for the full n8n pipeline diagram.

### Example API call (Python `requests`)

```python
import requests

payload = {
    "user_id": 1,
    "message": "Fever, headache, sore throat, and body aches for 48 hours.",
    "session_id": "optional-client-session",
}
r = requests.post("http://127.0.0.1:8000/chat", json=payload, timeout=120)
print(r.status_code, r.json())
```

Replace `user_id` with a real id from your `users` table after registering through the Streamlit UI.

## Workflow (n8n orchestrated)

1. User enters symptoms (Streamlit or `POST /chat`).
2. Python calls **n8n webhook** (`N8N_WEBHOOK_URL`).
3. n8n runs steps in order, each calling the Python API:
   - Emergency scan → History digest → Symptom Analyzer → Medical Knowledge → Recommendation → Monitoring
4. **Monitoring** saves the health record to SQLite and returns the final markdown report.
5. n8n **Assemble Response** prepends an emergency banner when needed and responds to the client.

Use `WORKFLOW_ENGINE=direct` to run all agents in one in-process CrewAI crew instead.

## Safety design notes

- Prominent **disclaimers** in the UI and agent instructions.
- Agents are instructed to **avoid definitive diagnosis**, **avoid dosing**, and **escalate emergencies**.
- A separate **pattern-based emergency hint** surfaces an additional banner when certain phrases appear.
- For real-world use, add clinician oversight, audit logging, regional compliance (e.g., HIPAA), and content policies appropriate to your jurisdiction.

## Optional extensions

- Voice I/O via Streamlit audio widgets
- MongoDB instead of SQLite for multi-node deployments
- OAuth2 / SSO instead of local password auth

## License

Use and modify responsibly; verify compliance before deploying in regulated healthcare environments.
