from pathlib import Path
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_FILE = PROJECT_ROOT / "data" / "dele_b1.db"


def get_task_types():
    with sqlite3.connect(DB_FILE) as connection:
        rows = connection.execute(
            "SELECT DISTINCT task_type FROM tasks ORDER BY task_type"
        ).fetchall()
    return [row[0] for row in rows]


def get_random_tasks(task_type, limit=1):
    with sqlite3.connect(DB_FILE) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT *
            FROM tasks
            WHERE task_type = ?
            ORDER BY RANDOM()
            LIMIT ?
            """,
            (task_type, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def get_rubric(task_type, rubric_id="B1_WRITING"):
    with sqlite3.connect(DB_FILE) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT *
            FROM rubric_criteria
            WHERE rubric_id = ? AND task_type IN (?, 'both')
            ORDER BY criterion_id, score_band DESC
            """,
            (rubric_id, task_type),
        ).fetchall()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    task_types = get_task_types()
    print("Task types:", task_types)

    for task_type in task_types:
        tasks = get_random_tasks(task_type, limit=1)
        rubric = get_rubric(task_type)
        print(f"{task_type}: sample task={tasks[0]['task_id'] if tasks else 'none'}")
        print(f"{task_type}: rubric rows={len(rubric)}")