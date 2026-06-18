"""Streamlit UI: login, chat, dashboard, reminders, daily tips."""

from __future__ import annotations

import random
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from auth.users import register_user, verify_user
from config import settings
from database import health_store
from services.langchain_workflow import healthcare_runnable
from services.emergency_detector import emergency_banner

DISCLAIMER = (
    "**Medical disclaimer:** This assistant is for general education only. "
    "It is **not** a doctor and **not** a substitute for professional medical advice, "
    "diagnosis, or treatment. For emergencies, contact local emergency services immediately."
)

DAILY_TIPS = [
    "Prioritize consistent sleep and daylight exposure to support mood and energy.",
    "Hydrate regularly; thirst is a late signal for many people.",
    "Wash hands before meals and after high-touch surfaces to reduce common infections.",
    "Schedule routine preventive care based on your clinician's guidance.",
    "Stretch lightly if you sit for long periods; movement supports circulation.",
]

RATE_LIMIT_HINT = (
    "The AI model is temporarily rate-limited. Please wait 10-20 seconds and try again. "
    "You can also switch the sidebar provider to Ollama if your local model is running."
)


def _ensure_session() -> None:
    if "user_id" not in st.session_state:
        st.session_state.user_id = None
    if "username" not in st.session_state:
        st.session_state.username = None
    if "llm_provider" not in st.session_state:
        provider = settings.llm_provider.strip().lower()
        st.session_state.llm_provider = provider if provider in {"groq", "ollama"} else "groq"


def _login_page() -> None:
    st.subheader("Sign in")
    u = st.text_input("Username")
    p = st.text_input("Password", type="password")
    if st.button("Login", type="primary"):
        uid = verify_user(u, p)
        if uid:
            st.session_state.user_id = uid
            st.session_state.username = u.strip()
            st.success("Logged in.")
            st.rerun()
        else:
            st.error("Invalid credentials.")
    st.divider()
    st.subheader("Create account")
    nu = st.text_input("New username", key="nu")
    np = st.text_input("New password", type="password", key="np")
    if st.button("Register"):
        ok, msg = register_user(nu, np)
        if ok:
            st.success(msg)
        else:
            st.warning(msg)


def _chat_tab() -> None:
    st.markdown(DISCLAIMER)
    provider_label = st.session_state.llm_provider.upper()
    st.caption(f"Current AI provider: {provider_label}")
    symptoms = st.text_area(
        "Describe your symptoms or ask a general health question",
        height=160,
        placeholder="Example: fever, headache, sore throat for 2 days...",
    )
    if st.button("Analyze with AI", type="primary"):
        if not symptoms.strip():
            st.warning("Please enter symptoms or a question.")
            return
        with st.spinner("Analyzing your question..."):
            try:
                out = healthcare_runnable.invoke(
                    {
                        "symptoms": symptoms,
                        "user_id": int(st.session_state.user_id),
                        "llm_provider": st.session_state.llm_provider,
                        "session_id": None,
                    }
                )
                if out["emergency_detected"]:
                    st.error(emergency_banner())
                st.markdown(str(out["reply_markdown"]))
            except Exception as exc:  # noqa: BLE001
                if "RateLimitError" in str(exc) or "rate_limit" in str(exc).lower():
                    st.warning(RATE_LIMIT_HINT)
                else:
                    st.error(f"Run failed: {exc}")


def _dashboard_tab() -> None:
    st.subheader("Recent health records")
    rows = health_store.list_records_for_user(int(st.session_state.user_id), limit=20)
    if not rows:
        st.info("No records yet. Use the Chat tab to create one.")
        return
    for r in rows:
        with st.expander(f"{r['created_at']} — {r['symptoms_text'][:80]}..."):
            st.write(f"**Severity hint:** {r.get('severity_hint')}")
            st.write(f"**Emergency flag:** {'yes' if r.get('emergency_flag') else 'no'}")
            if r.get("monitoring_summary"):
                st.markdown(r["monitoring_summary"])


def _reminders_tab() -> None:
    st.subheader("Medicine reminders (informational)")
    st.caption("This is a lightweight local list — not a certified medical alarm.")
    name = st.text_input("Medicine name (as labeled)")
    note = st.text_input("Schedule note (e.g., after breakfast)")
    if st.button("Add reminder"):
        if name.strip():
            rid = health_store.add_medicine_reminder(
                int(st.session_state.user_id), name, note
            )
            st.success(f"Saved reminder #{rid}")
        else:
            st.warning("Medicine name required.")
    st.divider()
    for rem in health_store.list_reminders(int(st.session_state.user_id)):
        c1, c2 = st.columns([4, 1])
        with c1:
            st.write(f"**{rem['medicine_name']}** — {rem['schedule_note']}")
        with c2:
            if st.button("Done", key=f"rm_{rem['id']}"):
                health_store.deactivate_reminder(int(rem["id"]), int(st.session_state.user_id))
                st.rerun()


def _tips_tab() -> None:
    st.subheader("Daily health tip")
    random.seed(str(st.session_state.user_id))
    tip = random.choice(DAILY_TIPS)
    st.info(tip)
    st.caption("Tips are general wellness ideas, not personalized medical advice.")


def main() -> None:
    st.set_page_config(page_title="Healthcare Assistant", layout="wide")
    _ensure_session()
    st.title("AI Healthcare Assistant (your wellwisher) ")
    st.markdown(DISCLAIMER)

    if st.session_state.user_id is None:
        _login_page()
        return

    st.sidebar.success(f"Signed in as **{st.session_state.username}** (id={st.session_state.user_id})")
    with st.sidebar.expander("AI settings"):
        provider_options = ["groq", "ollama"]
        st.radio(
            "AI provider",
            provider_options,
            index=provider_options.index(st.session_state.llm_provider),
            format_func=lambda value: "Groq" if value == "groq" else "Ollama",
            key="llm_provider",
            horizontal=True,
        )
        if st.session_state.llm_provider == "ollama":
            st.caption(f"Ollama model: `{settings.ollama_model}`")
        else:
            st.caption(f"Groq model: `{settings.groq_model}`")
        engine = settings.workflow_engine.strip().lower()
        st.caption(f"Workflow engine: **{engine}**")
        if engine == "n8n":
            st.caption(f"n8n webhook: `{settings.n8n_webhook_url}`")
    if st.sidebar.button("Logout"):
        st.session_state.user_id = None
        st.session_state.username = None
        st.rerun()

    tab_chat, tab_dash, tab_rem, tab_tips = st.tabs(
        ["Chat", "Health history", "Reminders", "Daily tip"]
    )
    with tab_chat:
        _chat_tab()
    with tab_dash:
        _dashboard_tab()
    with tab_rem:
        _reminders_tab()
    with tab_tips:
        _tips_tab()


if __name__ == "__main__":
    main()
