import getpass
import json
import sqlite3
import time

import openai

from database.interactions import log_interaction
from database.queries import DB_FILE, get_random_tasks, get_rubric, get_task_types
from guardrail.inference import predict_guardrail

from pathlib import Path

import os
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

YANDEX_CLOUD_FOLDER = os.getenv("YANDEX_CLOUD_FOLDER")
if not YANDEX_CLOUD_FOLDER:
    raise RuntimeError("There is no YANDEX_CLOUD_FOLDER in .env")

YANDEX_API_KEY = os.getenv("YANDEX_API_KEY")
if not YANDEX_API_KEY:
    raise RuntimeError("There is no YANDEX_API_KEY in .env")

YANDEX_CLOUD_MODEL = "qwen4-35b-a3b/latest"
RUBRIC_ID = "B1_WRITING"


PROMPT_PATH = (
    Path(__file__).resolve().parent
    / "prompts"
    / "dele_b1_feedback_es.txt"
)
INSTRUCTIONS = PROMPT_PATH.read_text(encoding="utf-8")


def choose_task_type():
    task_types = get_task_types()

    if not task_types:
        raise RuntimeError("No task types found in the database.")

    print("Available task types:")
    for index, task_type in enumerate(task_types, start=1):
        print(f"{index}. {task_type}")

    choice = input("Choose a task type by number: ").strip()

    if not choice.isdigit():
        raise ValueError("Enter a number from the list.")

    choice_index = int(choice) - 1

    if choice_index < 0 or choice_index >= len(task_types):
        raise ValueError("Choose one of the numbers shown.")

    return task_types[choice_index]


def read_student_text():
    print("\nWrite or paste your answer.")
    print("Finish by typing /END on a separate line and pressing Enter.")

    lines = []

    while True:
        line = input()
        if line.strip() == "/END":
            break
        lines.append(line)

    return "\n".join(lines).strip()


def get_task_by_type(task_type):
    tasks = get_random_tasks(task_type, limit=1)

    if not tasks:
        raise RuntimeError(f"No tasks found for {task_type}.")

    return tasks[0]


def get_rubric_for_prompt(task_type):
    rubric_rows = get_rubric(
        task_type=task_type,
        rubric_id=RUBRIC_ID,
    )

    if not rubric_rows:
        raise RuntimeError(f"No rubric found for {task_type}.")

    return [
        {
            "scale": row["scale_type"],
            "criterion": row["criterion_name_es"],
            "level": row["score_band"],
            "descriptor": row["descriptor_es"],
        }
        for row in rubric_rows
    ]


def log_guardrail_error(task, student_text, error, latency_ms):
    interaction_id = log_interaction(
        task_type=task["task_type"],
        status="error",
        selected_task_id=task["task_id"],
        rubric_id=RUBRIC_ID,
        student_text=student_text,
        latency_ms=latency_ms,
        error_message=f"Guardrail error: {error}",
    )

    print(f"Guardrail failed. Logged interaction: {interaction_id}")


def main():
    task_type = choose_task_type()
    task = get_task_by_type(task_type)
    rubric = get_rubric_for_prompt(task_type)

    print(f"\nSelected task: {task['task_id']}")
    print(f"\n{task['task_intro']}")
    print(f"\n{task['stimulus_text']}")
    print(f"\n{task['response_instructions']}")
    print(
        f"\nRequired length: "
        f"{task['answer_word_min']}–{task['answer_word_max']} words"
    )
    print(f"Rubric loaded: {len(rubric)} rows")

    student_text = read_student_text()

    if not student_text:
        raise SystemExit("No student text was entered.")

    word_count = len(student_text.split())
    print(f"\nSubmitted text: {word_count} words")

    guardrail_started = time.perf_counter()

    try:
        guardrail_result = predict_guardrail(student_text)
    except Exception as error:
        guardrail_latency_ms = (
            time.perf_counter() - guardrail_started
        ) * 1000
        log_guardrail_error(
            task,
            student_text,
            error,
            guardrail_latency_ms,
        )
        return

    guardrail_latency_ms = (
        time.perf_counter() - guardrail_started
    ) * 1000

    guardrail_label = guardrail_result["label"]
    guardrail_confidence = guardrail_result["confidence"]

    print("\nGuardrail result:", guardrail_result)

    if guardrail_label != "valid":
        interaction_id = log_interaction(
            task_type=task["task_type"],
            status="guardrail_rejected",
            selected_task_id=task["task_id"],
            rubric_id=RUBRIC_ID,
            student_text=student_text,
            guardrail_label=guardrail_label,
            guardrail_confidence=guardrail_confidence,
            latency_ms=guardrail_latency_ms,
        )

        print(
            "\nThe text was not sent to Yandex. "
            f"Logged interaction: {interaction_id}"
        )
        return

    api_key = getpass.getpass("Enter your Yandex AI Studio API key: ")

    client = openai.OpenAI(
        api_key=api_key,
        base_url="https://ai.api.cloud.yandex.net/v1",
        project=YANDEX_CLOUD_FOLDER,
        timeout=60.0,
        default_headers={
            "x-data-logging-enabled": "false"
        },
    )

    input_text = json.dumps(
        {
            "task": {
                "task_intro": task["task_intro"],
                "stimulus_text": task["stimulus_text"],
                "response_instructions": task["response_instructions"],
                "answer_word_min": task["answer_word_min"],
                "answer_word_max": task["answer_word_max"],
            },
            "rubric": rubric,
            "student_text": student_text,
        },
        ensure_ascii=False,
        indent=2,
    )

    llm_started = time.perf_counter()

    try:
        response = client.responses.create(
            model=f"gpt://{YANDEX_CLOUD_FOLDER}/{YANDEX_CLOUD_MODEL}",
            temperature=0.3,
            instructions=INSTRUCTIONS,
            input=input_text,
            max_output_tokens=5000,
            reasoning={"effort": "none"}
        )

        feedback = (response.output_text or "").strip()

        if response.status != "completed" or not feedback:
            details = getattr(response, "incomplete_details", None)
            usage = getattr(response, "usage", None)
            raise RuntimeError(
                f"Incomplete or empty response. "
                f"Status: {response.status}; "
                f"Details: {details}; Usage: {usage}"
            )

    except Exception as error:
        llm_latency_ms = (
            time.perf_counter() - llm_started
        ) * 1000

        interaction_id = log_interaction(
            task_type=task["task_type"],
            status="error",
            selected_task_id=task["task_id"],
            rubric_id=RUBRIC_ID,
            student_text=student_text,
            guardrail_label=guardrail_label,
            guardrail_confidence=guardrail_confidence,
            llm_provider="yandex_ai_studio",
            llm_model=YANDEX_CLOUD_MODEL,
            latency_ms=guardrail_latency_ms + llm_latency_ms,
            error_message=str(error),
        )

        print(f"\nModel request failed: {error}")
        print(f"Logged interaction: {interaction_id}")
        return

    llm_latency_ms = (
        time.perf_counter() - llm_started
    ) * 1000

    interaction_id = log_interaction(
        task_type=task["task_type"],
        status="completed",
        selected_task_id=task["task_id"],
        rubric_id=RUBRIC_ID,
        student_text=student_text,
        guardrail_label=guardrail_label,
        guardrail_confidence=guardrail_confidence,
        llm_provider="yandex_ai_studio",
        llm_model=YANDEX_CLOUD_MODEL,
        llm_feedback=feedback,
        latency_ms=guardrail_latency_ms + llm_latency_ms,
    )

    print("\nModel feedback:\n")
    print(feedback)
    print(f"\nLogged interaction: {interaction_id}")


if __name__ == "__main__":
    main()