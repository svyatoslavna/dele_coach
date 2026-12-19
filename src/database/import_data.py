import csv
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CSV_DIR = PROJECT_ROOT / "db_csv"
DB_FILE = PROJECT_ROOT / "data" / "dele_b1.db"


def read_csv(filename):
    path = CSV_DIR / filename
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def optional_int(value):
    return int(value) if value and value.strip() else None


def main():
    sources = read_csv("sources.csv")
    tasks = read_csv("tasks.csv")
    rubric_rows = read_csv("rubric_criteria.csv")

    with sqlite3.connect(DB_FILE) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        table_names = ("sources", "tasks", "rubric_criteria")
        counts = {
            table: connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            for table in table_names
        }

        if any(counts.values()):
            raise RuntimeError(
                "Import stopped: target tables already contain data. "
                "Clear or recreate the local database before retrying."
            )

        connection.executemany(
            """
            INSERT INTO sources
                (source_id, title, author, publisher, year, edition, isbn)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row["source_id"],
                    row["title"],
                    row["author"] or None,
                    row["publisher"] or None,
                    optional_int(row["year"]),
                    row["edition"] or None,
                    row["isbn"] or None,
                )
                for row in sources
            ],
        )

        connection.executemany(
            """
            INSERT INTO tasks
                (task_id, exam_component, task_type, task_intro,
                 stimulus_text, response_instructions,
                 answer_word_min, answer_word_max, provenance)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row["task_id"],
                    row["exam_component"],
                    row["task_type"],
                    row["task_intro"],
                    row["stimulus_text"],
                    row["response_instructions"],
                    int(row["answer_word_min"]),
                    int(row["answer_word_max"]),
                    row["provenance"],
                )
                for row in tasks
            ],
        )

        connection.executemany(
            """
            INSERT INTO rubric_criteria
                (rubric_id, level, task_type, scale_type, criterion_id,
                 criterion_name_es, criterion_name_ru, score_band,
                 descriptor_es, descriptor_ru, source_id, page)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row["rubric_id"],
                    row["level"],
                    row["task_type"],
                    row["scale_type"],
                    row["criterion_id"],
                    row["criterion_name_es"],
                    row["criterion_name_ru"],
                    int(row["score_band"]),
                    row["descriptor_es"],
                    row["descriptor_ru"],
                    row["source_id"],
                    optional_int(row["page"]),
                )
                for row in rubric_rows
            ],
        )

    print("Imported rows:")
    print(f"  sources: {len(sources)}")
    print(f"  tasks: {len(tasks)}")
    print(f"  rubric_criteria: {len(rubric_rows)}")


if __name__ == "__main__":
    main()