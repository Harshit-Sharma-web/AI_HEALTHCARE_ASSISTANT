"""Persist and query user health history."""

from __future__ import annotations

from typing import Any, Optional

from database.connection import get_connection


def save_health_record(
    user_id: int,
    symptoms_text: str,
    *,
    severity_hint: Optional[str] = None,
    emergency_flag: bool = False,
    symptom_analysis: Optional[str] = None,
    medical_info: Optional[str] = None,
    recommendations: Optional[str] = None,
    monitoring_summary: Optional[str] = None,
    full_response: Optional[str] = None,
) -> int:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO health_records (
                user_id, symptoms_text, severity_hint, emergency_flag,
                symptom_analysis, medical_info, recommendations,
                monitoring_summary, full_response
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                symptoms_text,
                severity_hint,
                1 if emergency_flag else 0,
                symptom_analysis,
                medical_info,
                recommendations,
                monitoring_summary,
                full_response,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_records_for_user(user_id: int, limit: int = 50) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, symptoms_text, severity_hint, emergency_flag,
                   created_at, monitoring_summary
            FROM health_records
            WHERE user_id = ?
            ORDER BY datetime(created_at) DESC
            LIMIT ?
            """,
            (user_id, limit),
        )
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def recurring_symptom_summary(user_id: int) -> str:
    """Lightweight heuristic: list recent symptom lines containing same tokens."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT symptoms_text, created_at
            FROM health_records
            WHERE user_id = ?
            ORDER BY datetime(created_at) DESC
            LIMIT 10
            """,
            (user_id,),
        )
        rows = [r["symptoms_text"] for r in cur.fetchall()]
    finally:
        conn.close()
    if not rows:
        return "No prior entries."
    lowered = [r.lower() for r in rows]
    tokens: dict[str, int] = {}
    for line in lowered:
        for word in line.replace(",", " ").split():
            if len(word) > 3:
                tokens[word] = tokens.get(word, 0) + 1
    top = sorted(tokens.items(), key=lambda x: x[1], reverse=True)[:5]
    if not top:
        return "Insufficient text for recurring pattern summary."
    return "Frequently mentioned terms in recent visits: " + ", ".join(
        f"{w} ({c}x)" for w, c in top
    )


def add_medicine_reminder(user_id: int, medicine_name: str, schedule_note: str) -> int:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO medicine_reminders (user_id, medicine_name, schedule_note)
            VALUES (?, ?, ?)
            """,
            (user_id, medicine_name.strip(), schedule_note.strip()),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_reminders(user_id: int) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, medicine_name, schedule_note, active, created_at
            FROM medicine_reminders
            WHERE user_id = ? AND active = 1
            ORDER BY datetime(created_at) DESC
            """,
            (user_id,),
        )
        return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def max_record_id_for_user(user_id: int) -> int:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT COALESCE(MAX(id), 0) AS m FROM health_records WHERE user_id = ?",
            (user_id,),
        )
        row = cur.fetchone()
        return int(row["m"]) if row else 0
    finally:
        conn.close()


def deactivate_reminder(reminder_id: int, user_id: int) -> None:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE medicine_reminders SET active = 0
            WHERE id = ? AND user_id = ?
            """,
            (reminder_id, user_id),
        )
        conn.commit()
    finally:
        conn.close()
