CREATE TABLE IF NOT EXISTS sources (
    source_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT,
    publisher TEXT,
    year INTEGER,
    edition TEXT,
    isbn TEXT
);

CREATE TABLE IF NOT EXISTS tasks (
    task_id TEXT PRIMARY KEY,
    exam_component TEXT NOT NULL,
    task_type TEXT NOT NULL,
    task_intro TEXT NOT NULL,
    stimulus_text TEXT NOT NULL,
    response_instructions TEXT NOT NULL,
    answer_word_min INTEGER NOT NULL,
    answer_word_max INTEGER NOT NULL
        CHECK (answer_word_max >= answer_word_min),
    provenance TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rubric_criteria (
    rubric_id TEXT NOT NULL,
    level TEXT NOT NULL,
    task_type TEXT NOT NULL,
    scale_type TEXT NOT NULL,
    criterion_id TEXT NOT NULL,
    criterion_name_es TEXT NOT NULL,
    criterion_name_ru TEXT NOT NULL,
    score_band INTEGER NOT NULL,
    descriptor_es TEXT NOT NULL,
    descriptor_ru TEXT NOT NULL,
    source_id TEXT NOT NULL,
    page INTEGER,
    PRIMARY KEY (
        rubric_id, level, task_type, scale_type, criterion_id, score_band
    ),
    FOREIGN KEY (source_id) REFERENCES sources(source_id)
);

CREATE TABLE IF NOT EXISTS interactions ( -- Create the table if it doesn't exist
    interaction_id INTEGER PRIMARY KEY AUTOINCREMENT, -- Unique interaction ID
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, -- Record creation time
    task_type TEXT NOT NULL, -- Task type, e.g. tarea1
    selected_task_id TEXT, -- ID of the selected task
    rubric_id TEXT, -- ID of the rubric used
    student_text TEXT, -- Student's response
    guardrail_label TEXT, -- Guardrail result: valid or invalid
    guardrail_confidence REAL, -- Guardrail confidence score
    llm_provider TEXT, -- LLM provider
    llm_model TEXT, -- LLM model name
    llm_feedback TEXT, -- LLM feedback
    latency_ms REAL, -- Processing time in milliseconds
    status TEXT NOT NULL, -- Final processing status
    error_message TEXT, -- Error message, if any
    FOREIGN KEY (selected_task_id) REFERENCES tasks(task_id) -- Link to the selected task
);