# DELE B1 Writing Coach

A small educational prototype for practising the writing tasks of the Spanish DELE B1 exam (Tarea 1 and Tarea 2). A learner selects a task, writes a response, and receives draft feedback in Spanish.

## How it works

The Python application retrieves a task and its rubric from SQLite, then sends the learner's text to a guardrail classifier. If the response is labelled `valid`, the task, rubric, and response are sent to Qwen through Yandex AI Studio. If it is labelled `invalid`, the LLM is not called. The application saves the interaction status and result in SQLite.

The guardrail checks relevance only. It does not grade the essay. Qwen feedback is for practice, may contain mistakes, and is not an official DELE score.

```mermaid
flowchart TD
    USER["User"]
    ORCH["Orchestration layer<br/>Python application"]
    DB[("SQLite:<br/>tasks - rubric - logs")]
    GUARD["Guardrail:<br/>response relevance check"]
    LLM["Qwen<br/>via Yandex AI Studio"]

    USER -->|"Selects task type"| ORCH
    ORCH -->|"Requests a task and rubric"| DB
    DB -->|"Returns the selected task and rubric"| ORCH
    ORCH -->|"Displays the task"| USER
    USER -->|"Submits a response"| ORCH
    ORCH -->|"Passes the text"| GUARD
    GUARD -->|"valid / invalid"| ORCH
    ORCH -->|"Only if valid: task + rubric + response"| LLM
    LLM -->|"Feedback in Spanish"| ORCH
    ORCH -->|"Saves status and result"| DB
    ORCH -->|"Feedback or rejection"| USER
```

Task and rubric data are retrieved from SQLite with SQL queries. This is structured database retrieval, not vector-based RAG. The current application does not use LLM function calling or MCP - Python controls the sequence of operations.

## Project structure

```text
dele_coach/
├── .env.example
├── .gitignore
├── README.md
├── report.md
├── requirements.txt
├── notebooks/
│   ├── dele_coach_demo_en.ipynb
│   ├── dele_coach_demo_ru.ipynb
│   └── guardrail_training.ipynb
└── src/
    ├── dele_b1_coach.py
    ├── database/
    │   ├── create_db.py
    │   ├── import_data.py
    │   ├── interactions.py
    │   ├── queries.py
    │   └── schema.sql
    ├── guardrail/
    │   └── inference.py
    └── prompts/
        └── dele_b1_feedback_es.txt
```

The SQLite database, CSV source data, and model weights are not stored in this repository. The application expects a local database at `data/dele_b1.db`.

## Run locally

1. Clone the repository and enter its folder.
2. Create and activate a virtual environment, then install dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Create `.env` from `.env.example` and set `YANDEX_CLOUD_FOLDER` and `YANDEX_API_KEY`. Keep `.env` private. Do not commit it.
4. Make sure the local database exists at `data/dele_b1.db`.
5. Run the application:

   ```bash
   python src/dele_b1_coach.py
   ```

The guardrail weights are loaded from Hugging Face (`svyatoslavna/dele_model`). Qwen is called remotely through Yandex AI Studio.

## Notebooks and report

- [Demo notebook (English)](notebooks/dele_coach_demo_en.ipynb)
- [Demo notebook (Russian)](notebooks/dele_coach_demo_ru.ipynb)
- [Guardrail training notebook](notebooks/guardrail_training.ipynb)
- [Project report (Russian)](report.md)

## Evaluation snapshot

- **Guardrail:** test F1 = **0.9677** (target ≥ 0.80), on a held-out set of 60 examples. The labelled dataset is synthetic, so this result is preliminary.
- **LLM feedback:** mean expert rating = **3.8/5** on five outputs, rated by one reviewer. This is a small, preliminary sample.
- **End-to-end scenarios:** 4 of 5 passed (80%). A long prompt-injection example was incorrectly labelled `valid` by the guardrail.
- **Latency from Colab logs:** median **10.04 s** for 8 successful Qwen responses. Median **5.16 s** across 11 completed user-facing outcomes, including guardrail rejections. Both exceed the 5-second target.

The project currently focuses on DELE B1 writing. Its task database contains six tasks. LLM feedback and guardrail decisions should be checked critically, especially on long or adversarial submissions.

**Future work includes adding a frontend, expanding the task bank and supported CEFR levels, and developing a listening practice component.**