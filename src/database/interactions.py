from pathlib import Path
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_FILE = PROJECT_ROOT / "data" / "dele_b1.db"


def log_interaction(
    task_type,
    status,
    selected_task_id=None,
    rubric_id=None,
    student_text=None,
    guardrail_label=None,
    guardrail_confidence=None,
    llm_provider=None,
    llm_model=None,
    llm_feedback=None,
    latency_ms=None,
    error_message=None,
):
    insert_sql = """
        INSERT INTO interactions (
            task_type,
            selected_task_id,
            rubric_id,
            student_text,
            guardrail_label,
            guardrail_confidence,
            llm_provider,
            llm_model,
            llm_feedback,
            latency_ms,
            status,
            error_message
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    values = (
        task_type,
        selected_task_id,
        rubric_id,
        student_text,
        guardrail_label,
        guardrail_confidence,
        llm_provider,
        llm_model,
        llm_feedback,
        latency_ms,
        status,
        error_message,
    )

    with sqlite3.connect(DB_FILE) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        cursor = connection.execute(insert_sql, values)
        interaction_id = cursor.lastrowid

    return interaction_id

if __name__ == "__main__":
    with sqlite3.connect(DB_FILE) as connection:
        task = connection.execute(
            "SELECT task_id, task_type FROM tasks ORDER BY task_id LIMIT 1"
        ).fetchone()

    task_id, task_type = task

    interaction_id = log_interaction(
        task_type=task_type,
        status="test",
        selected_task_id=task_id,
        rubric_id="B1_WRITING",
        student_text="Este es un texto de prueba.",
        guardrail_label="valid",
        guardrail_confidence=0.9,
        llm_provider="test",
        llm_model="test",
        llm_feedback="Feedback...",
        latency_ms=100.0,
    )

    with sqlite3.connect(DB_FILE) as connection:
        saved_row = connection.execute(
            """
            SELECT interaction_id, task_type, status
            FROM interactions
            WHERE interaction_id = ?
            """,
            (interaction_id,),
        ).fetchone()

    print("Saved test interaction:", saved_row)