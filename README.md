# DELE B1 Writing Coach

A prototype for practicing the writing tasks of the DELE B1 Spanish exam (Tarea 1 and Tarea 2).

## Project scope

- Provide original practice prompts based on general task formats.
- Use a guardrail to decide whether a submission is relevant to the writing task (`valid` / `invalid`).
- Provide feedback based on writing criteria.

The guardrail checks whether a submission is appropriate to process; it does not assess writing quality. The prototype does not issue an official DELE score.

## Status

The practice-task tables and a preliminary guardrail model have been prepared. Database integration, LLM feedback, orchestration, evaluation, and the demonstration workflow are still in progress.

## Data and model files

Datasets, trained model weights, and local database files are kept outside Git, in accordance with the project requirements. They are excluded by `.gitignore`.
