# InnoBench AI

> **From Repository Intelligence to Verified AI Coding Benchmarks.**

InnoBench AI is an automated, reproducible software-engineering benchmark generation and container verification pipeline built for the **Innodata AI Hackathon 2026**. Given an unmodified open-source repository (`pallets/click` pinned at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`), InnoBench AI analyzes AST structure, generates non-overlapping feature-development tasks, verifies minimal reference patches and fail-to-pass/mutation-tested test suites, packages self-contained **Harbor 0.25.0** tasks, executes containerized **Docker + NOP + Oracle** evaluations, and surfaces every artifact in an interactive **Streamlit** dashboard.

---

## Table of Contents

1. [Problem Statement](#1-problem-statement)
2. [Proposed Solution](#2-proposed-solution)
3. [Why InnoBench AI Is Different](#3-why-innobench-ai-is-different)
4. [Key Features](#4-key-features)
5. [System Architecture](#5-system-architecture)
6. [Technology Stack](#6-technology-stack)
7. [End-to-End Pipeline Explanation](#7-end-to-end-pipeline-explanation)
8. [Generated Benchmark Task Overview](#8-generated-benchmark-task-overview)
9. [Verified Validation Results](#9-verified-validation-results)
10. [Dashboard Showcase](#10-dashboard-showcase)
11. [Installation & Configuration](#11-installation--configuration)
12. [Execution & Testing](#12-execution--testing)
13. [Project Structure](#13-project-structure)
14. [Limitations & Future Improvements](#14-limitations--future-improvements)
15. [Documentation & Acknowledgements](#15-documentation--acknowledgements)

---

## 1. Problem Statement

Evaluating coding agents requires realistic, repository-specific feature tasks with deterministic grading environments. Manually curating benchmark tasks is slow, error-prone, and frequently suffers from weak test suites that miss subtle regressions, instruction leaks that reveal reference patches, or unreproducible local environments.

## 2. Proposed Solution

InnoBench AI replaces ad-hoc manual benchmark authoring with a structured 8-phase engineering pipeline:
- **Static & Test Intelligence:** Extracts real modules, AST symbols, dependencies, and test coverage mappings directly from a pinned baseline commit without mutating the repository.
- **Automated Specification & Verification:** Enforces Pydantic schemas, pairwise task diversity bounds, scope-checked reference patches, 7-category feature tests, and mutation detection.
- **Containerized Harbor 0.25.x Execution:** Packages every task into isolated Docker images and validates strict dual polarity: **NOP = `0.0`** and **Oracle = `1.0`**.

## 3. Why InnoBench AI Is Different

| Traditional Benchmark Curation | InnoBench AI Pipeline |
| --- | --- |
| Manual, unstandardized problem authoring | Repository-grounded AST & opportunity synthesis (`5/6` validated) |
| Potential task overlap across tasks | Quantified pairwise overlap filter (`max = 0.0421 < 0.45`) |
| Unverified test quality | `100%` acceptance criteria coverage + `10/10` (`100%`) mutation detection |
| Risk of patch leakage or flaky environments | Automated leak checks + Harbor `0.25.0` `harbor lint` + isolated Docker images |
| Single pass/fail script | Complete NOP (`0.0`) vs Oracle (`1.0`) telemetry & 9-page audit dashboard |

## 4. Key Features

- **Provider-Independent LLM Abstraction (`llm_provider.py`):** Supports Google Gemini, OpenAI, and Anthropic APIs with timeouts, retries, env-var credential resolution, and deterministic offline fixture fallback.
- **Non-Destructive Baseline Guarantee:** `baselines/click` stays untouched (`git status --short` clean) across all phases.
- **Mutation-Verified Test Generation:** `38` scenarios across `7` categories generating `41` runtime feature pytest cases verified against both unmodified baseline and patched code.
- **Harbor `0.25.0` Compliance:** Every task includes `instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/` (evaluator-only), and `tests/` (`0` lint findings).
- **InnoBench AI Streamlit Dashboard:** 9 interactive pages powered strictly by real generated JSON, Markdown, patch, and container log artifacts.

## 5. System Architecture

```mermaid
flowchart LR
    A["Baseline Repo<br/>pallets/click @ cf19179e"] --> B["Phase 2: Repository<br/>Analysis Engine"]
    B --> C["Phase 3: Task<br/>Generation Engine"]
    C --> D["Phase 4: Reference<br/>Implementations"]
    C --> E["Phase 5: Automated<br/>Test & Mutation Engine"]
    D --> E
    D --> F["Phase 6: Harbor 0.25.x<br/>Packaging"]
    E --> F
    F --> G["Phase 7: Docker Build +<br/>NOP (0.0) & Oracle (1.0)"]
    G --> H["Phase 8: InnoBench AI<br/>9-Page Dashboard"]
```

For detailed component diagrams and sequence flows, see [docs/architecture.md](docs/architecture.md) and [docs/pipeline_flow.md](docs/pipeline_flow.md).

## 6. Technology Stack

- **Core Pipeline:** Python `>=3.11` (verified on Python `3.14.0`), `ast`, `tomllib`, Pydantic `v2.12.5`
- **Containerization & Benchmark Runner:** Docker CLI `29.10.1` (WSL 2 backend), Harbor `0.25.0`
- **Test & Quality Tooling:** `pytest 9.1.1` / `9.2.0`, controlled mutation runner, `harbor lint`
- **Dashboard & Analytics:** `streamlit 1.58.0`, `plotly 7.2.0`, `pandas 3.0.1`

## 7. End-to-End Pipeline Explanation

1. **Phase 1 — Baseline Verification:** Pinned `pallets/click` (`v8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`); baseline suite passed (`2,350` passed, `0` failed).
2. **Phase 2 — Repository Analysis (`analyze-repo`):** Scanned `179` files, `17` source modules (`12,706` LOC), `81` classes, `387` methods, `59` test files, `12` feature categories, and `6` opportunities.
3. **Phase 3 — Task Generation (`generate-tasks`):** Validated `5` distinct tasks (mean quality score `9.25/10`, max overlap `0.0421`) using offline `sample_fixture` mode (with full live LLM adapters ready when env keys are configured).
4. **Phase 4 — Reference Implementation (`generate-refs`):** Produced `5` minimal reference patches (`+40` to `+120` lines), passing scope, AST, import, and local regression tests (`0` failures).
5. **Phase 5 — Automated Test Generation (`generate-tests`):** Produced `41` feature pytest cases (`100%` AC mapping) failing on baseline, passing on reference, and catching `10/10` (`100%`) injected mutations.
6. **Phase 6 — Harbor Packaging (`package-harbor`):** Built `5` Harbor `0.25.x` packages with zero `harbor lint` findings and verified instruction leak freedom.
7. **Phase 7 — Container Evaluation (`evaluate-harbor`):** Ran Docker builds (`5/5`), Harbor NOP trials (`5/5` reward `0.0`), and Harbor Oracle trials (`5/5` reward `1.0`).
8. **Phase 8 — InnoBench AI Dashboard (`streamlit run dashboard/app.py`):** 9-page interactive telemetry & audit platform.

## 8. Generated Benchmark Task Overview

| Task ID | Feature Title | Target Modules | Complexity | Quality | Tests |
| --- | --- | --- | --- | ---: | ---: |
| `click_key_value_param_type` | KeyValue Structured Parameter Type for Key-Value CLI Pairs | `click.types`, `click` | `medium` | `9.31` | `11` |
| `click_cli_schema_export` | Deterministic Markdown and JSON CLI Schema Formatter on Command | `click.formatting`, `click.core` | `medium` | `9.26` | `7` |
| `click_declarative_option_constraints` | Declarative Mutually Exclusive and Co-Required Option Constraints | `click.core`, `click.exceptions` | `medium-high` | `9.12` | `7` |
| `click_nushell_completion_backend` | Nushell Completion Backend Registered via ShellComplete | `click.shell_completion` | `medium` | `9.18` | `8` |
| `click_runner_result_telemetry` | CliRunner Result Execution Timing and Structured Output Helpers | `click.testing` | `low` | `9.39` | `8` |

## 9. Verified Validation Results

| Verification Check | Observed Result | Artifact Evidence |
| --- | --- | --- |
| Baseline Click Suite | **`2,350` passed, `0` failed** (`13.48s`) | [reports/baseline_report.json](reports/baseline_report.json) |
| Repository Analysis | **`179` files, `0` AST parse errors** | [outputs/repository_analysis/analysis_report.md](outputs/repository_analysis/analysis_report.md) |
| Task Quality & Diversity | **`9.25 / 10` mean quality, `0.0421` max overlap** | [outputs/task_generation/task_quality_report.json](outputs/task_generation/task_quality_report.json) |
| Mutation Detection | **`10 / 10` (`100.0%`) mutations detected** | [outputs/generated_tests/test_quality_report.json](outputs/generated_tests/test_quality_report.json) |
| Harbor Packaging (`0.25.0`) | **`5 / 5` valid, `0` lint findings** | [outputs/harbor_tasks/harbor_package_validation.json](outputs/harbor_tasks/harbor_package_validation.json) |
| Docker Builds | **`5 / 5` passed** (`2.33s`–`3.35s`) | [outputs/harbor_validation/docker_build_report.json](outputs/harbor_validation/docker_build_report.json) |
| Harbor NOP Trials | **`5 / 5` reward `0.0`** (`expected_nop_feature_failure`) | [outputs/harbor_validation/reward_summary.json](outputs/harbor_validation/reward_summary.json) |
| Harbor Oracle Trials | **`5 / 5` reward `1.0`** (`none` failures) | [outputs/harbor_validation/reward_summary.json](outputs/harbor_validation/reward_summary.json) |
| Repository Automated Tests | **`21 / 21` pytest tests passed** (`7` test suites) | [tests/](tests/) |

## 10. Dashboard Showcase (Version 2.0)

Launch **InnoBench AI v2.0** (`streamlit run dashboard/app.py`) to inspect all 9 live views backed directly by Phase 1–7 artifacts:

1. **Executive Overview** — Hero & repository telemetry pills, 8 pipeline KPI cards, horizontal 8-stage stepper, NOP (`0.0`) vs Oracle (`1.0`) spotlight cards, and reward chart.
2. **Repository Intelligence** — File distribution donut, top LOC modules chart, extracted feature cards, dependency analytics, and test inventory.
3. **AI Task Generation** — 5 benchmark task cards with complexity & quality badges, quality dimensions Plotly chart, pairwise diversity table, and task inspector.
4. **Reference Implementations** *(Evaluator-Only)* — Security isolation banner, patch validation cards, regression audits, and downloadable `.patch` inspection.
5. **Test Intelligence** — 41 feature tests, 7-category scenario chart, baseline-fail/reference-pass charts, and 10/10 mutation table.
6. **Harbor Packages** — Package validation cards, `harbor lint` matrix, tree explorer, `instruction.md`, `task.toml`, `Dockerfile`, and `tests/test.sh`.
7. **NOP vs Oracle Evaluation** — Side-by-side reward cards, grouped reward/duration Plotly charts, per-task execution matrix, and CSV download.
8. **Execution Logs** — Modern terminal log viewer with task/stage filters, search, and log file downloads.
9. **Report Center** — Categorized JSON/Markdown cards, individual downloads, and Markdown Executive Summary export.

### Live Dashboard Screenshots

![InnoBench AI v2.0 Executive Overview Top](docs/assets/screenshots/overview_top.png)

![InnoBench AI v2.0 Pipeline and NOP vs Oracle Rewards](docs/assets/screenshots/overview_pipeline_rewards.png)

![InnoBench AI v2.0 AI Task Generation](docs/assets/screenshots/task_generation.png)

![InnoBench AI v2.0 NOP vs Oracle Evaluation](docs/assets/screenshots/nop_vs_oracle.png)

![InnoBench AI v2.0 Execution Logs Terminal Viewer](docs/assets/screenshots/execution_logs.png)

## 11. Installation & Configuration

Full Windows 11 step-by-step instructions (Python, Git, WSL 2, Docker Desktop, Harbor `0.25.0`, Streamlit, optional LLM API env vars) are documented in:
- [docs/installation.md](docs/installation.md)
- [docs/troubleshooting.md](docs/troubleshooting.md)

Quick start from `Innodata-AI-Hackathon/`:

```powershell
pip install -e .
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

Optional environment variables for live LLM synthesis (never hardcoded):
`GEMINI_API_KEY`, `GOOGLE_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`.

## 12. Execution & Testing

See [docs/reproducibility.md](docs/reproducibility.md) for all Phase 2–7 CLI flags (`analyze-repo`, `generate-tasks`, `generate-refs`, `generate-tests`, `package-harbor`, `evaluate-harbor`) and direct Harbor CLI invocations.

```powershell
# Run fast dashboard + security + resilience tests (~5.5s):
pytest tests/test_dashboard.py -v

# Run complete pipeline + UI test suite (21 tests):
pytest -v --tb=short
```

## 13. Project Structure

See [docs/project_structure.md](docs/project_structure.md) for the complete tree covering `src/`, `baselines/`, `outputs/`, `dashboard/`, `tests/`, `docs/`, and `submission/`.

## 14. Limitations & Future Improvements

- **Provenance Note:** In the recorded baseline execution without external LLM API keys configured, Phase 3 ran in `sample_fixture` mode, Phase 4 in `manually_authored_fixture` mode, and Phase 5 in `deterministic_template` mode. Applying the pipeline to arbitrary unseen repositories requires a configured LLM API key.
- **Current Scope:** Static AST analyzer targets Python repositories; containerized validation requires Docker Desktop (WSL 2 Linux engine).
- **Future Work:** Evaluating external AI coding agents (e.g., Codex / Claude Code / SWE-agent) inside the verified Harbor `0.25.0` containers and extending AST intelligence beyond Python.

See [docs/security_and_limitations.md](docs/security_and_limitations.md) and [docs/benchmark_evaluation.md](docs/benchmark_evaluation.md).

## 15. Documentation & Acknowledgements

- Target benchmark software: [`pallets/click`](https://github.com/pallets/click) (`8.5.1`, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
- Benchmark runner standard: Harbor `0.25.0`.
- Complete documentation index: [docs/project_audit.md](docs/project_audit.md), [submission/demo_script.md](submission/demo_script.md), and [submission/final_submission_checklist.md](submission/final_submission_checklist.md).
