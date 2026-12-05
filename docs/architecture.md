# System Architecture — InnoBench AI

**Tagline:** *From Repository Intelligence to Verified AI Coding Benchmarks*  
**Implementation Root:** `Innodata-AI-Hackathon/src/benchmark_pipeline/` & `Innodata-AI-Hackathon/dashboard/`

---

## 1. High-Level End-to-End Architecture

InnoBench AI automates the complete software engineering benchmark lifecycle — transforming a raw pinned GitHub repository into containerized, Harbor `0.25.x` task packages verified via dual execution (`NOP = 0.0` vs `Oracle = 1.0`) and inspected through a 9-page telemetry dashboard.

```mermaid
flowchart TB
    Repo["Pinned Git Repository<br/>pallets/click @ cf19179e8e2f"] --> Phase1["Phase 1: Baseline Runner<br/>.venv-baseline pytest (2,350 passed)"]
    Phase1 --> Phase2["Phase 2: Repository Analysis Engine<br/>Scanner + Python AST + Deps + Test Mapper"]
    Phase2 --> AnalysisOut["outputs/repository_analysis/<br/>analysis_report.json & .md, manifest.json"]
    AnalysisOut --> Phase3["Phase 3: Task Generation Engine<br/>Opportunity Validator + LLM/Fixture + Diversity & Quality"]
    Phase3 --> TaskOut["outputs/task_generation/<br/>generated_tasks.json & task_quality_report.json"]
    TaskOut --> Phase4["Phase 4: Reference Implementation Engine<br/>Context + Plan + Patch + Scope/Syntax/Regression Validator"]
    Phase4 --> RefOut["outputs/reference_implementations/<br/>solution.patch & validation_report.json"]
    TaskOut --> Phase5
    RefOut --> Phase5["Phase 5: Automated Test Suite Engine<br/>AC Mapping + 7-Cat Pytest + Baseline/Ref + Mutation Tester"]
    Phase5 --> TestOut["outputs/generated_tests/<br/>test_feature.py & mutation_report.json"]
    TaskOut --> Phase6
    RefOut --> Phase6
    TestOut --> Phase6["Phase 6: Harbor 0.25.x Packager<br/>instruction.md + task.toml + Dockerfile + test.sh + solve.sh"]
    Phase6 --> PkgOut["outputs/harbor_tasks/&lt;task_id&gt;/<br/>5 harbor lint-clean packages"]
    PkgOut --> Phase7["Phase 7: Harbor Evaluator<br/>Docker Build + NOP Run + Oracle Run"]
    Phase7 --> EvalOut["outputs/harbor_validation/<br/>reward_summary.json & harbor_jobs/ logs"]
    AnalysisOut --> Phase8
    TaskOut --> Phase8
    RefOut --> Phase8
    TestOut --> Phase8
    PkgOut --> Phase8
    EvalOut --> Phase8["Phase 8: InnoBench AI Dashboard<br/>Streamlit 9-Page Analytics & Audit UI"]
```

---

## 2. Core Modules Breakdown

### 2.1 Phase 1: Baseline Repository Setup & Verification
- **Purpose:** Lock an unmodified reference repository at a stable tagged commit with passing existing tests.
- **Inputs:** Official upstream Git URL (`https://github.com/pallets/click.git`), commit hash `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (`v8.5.1`).
- **Processing:** Creates isolated test venv `.venv-baseline`, runs `pytest -p no:cacheprovider -v --tb=short` inside `baselines/click`.
- **Outputs:** `reports/baseline_report.json`, `reports/baseline_report.md`, `logs/baseline_pytest.log`.
- **Technologies & Dependencies:** Git (`2.55.0`), `uv`, `pytest 9.2.0` (isolated).
- **Validation:** Exit code `0`, `2,350 passed`, `0 failed`, working tree verified clean (`git status --short` empty).

### 2.2 Phase 2: Repository Analysis Engine (`benchmark_pipeline.repo_analyzer`)
- **Purpose:** Build structured codebase intelligence without running untrusted code or modifying `baselines/click`.
- **Inputs:** Local baseline repository directory (`baselines/click`).
- **Processing:**
  - `scanner.py`: Walks repository excluding `.git`, virtualenvs, and cache dirs to build `RepositoryManifest`.
  - `ast_analyzer.py`: Uses Python stdlib `ast` to extract modules, classes, inheritance edges, methods, decorators, docstrings, function signatures, and internal/external imports.
  - `dependency_analyzer.py`: Parses `pyproject.toml` and build metadata (`flit_core.buildapi`, `requires-python>=3.10`, tool configs).
  - `test_analyzer.py`: Indexes `59` test files, `568` static test functions, fixtures, markers, and source-to-test mappings.
  - `feature_extractor.py` & `opportunity_discoverer.py`: Synthesizes `12` existing feature categories and `6` grounded candidate feature opportunities.
- **Outputs:** `repository_manifest.json`, `analysis_report.json`, `analysis_report.md`.
- **Technologies:** Python `3.14` stdlib (`ast`, `tomllib`, `hashlib`, `pathlib`), Pydantic `v2`.
- **Validation:** `0` parse errors across `179` scanned files (`17` source modules, `12,706` LOC); unit-tested on synthetic broken AST files and real `baselines/click`.

### 2.3 Phase 3: Task Generation Engine (`benchmark_pipeline.task_generator`)
- **Purpose:** Generate 5 genuinely distinct, non-overlapping feature-development specifications traceable to Phase 2 opportunities.
- **Inputs:** `analysis_report.json`, `repository_manifest.json`.
- **Processing:**
  - `opportunity_validator.py`: Filters grounded opportunities (accepts 5, rejects 1 lower-value/redundant candidate).
  - `context_builder.py`: Assembles compact module/API context for target files.
  - `llm_provider.py`: Provider-independent REST client (`GeminiProvider`, `OpenAIProvider`, `AnthropicProvider` via `urllib.request`) with env-var key detection, timeouts, retries, and strict Pydantic schema enforcement; supports `fixture` mode when no external API key is supplied.
  - `diversity_engine.py` & `quality_scorer.py`: Computes pairwise Jaccard lexical/module overlap (`max_pair_overlap = 0.0421 < 0.45`) and 6-dimension quality scores (`mean = 9.25/10`).
- **Outputs:** `generated_tasks.json`, `task_quality_report.json`, `opportunities_validated.json`, `task_generation_report.md`.
- **Validation:** Rejects missing API keys for live providers, bad commit hashes, duplicate tasks, and malformed JSON responses in `tests/test_task_generator.py`.

### 2.4 Phase 4: Reference Implementation Engine (`benchmark_pipeline.ref_implementer`)
- **Purpose:** Produce minimal, idiomatic reference patches and prove they preserve all existing Click behavior.
- **Inputs:** `generated_tasks.json` + baseline source files.
- **Processing:**
  - `context_retriever.py` & `planner.py`: Maps each task to allowed target files and implementation steps (`implementation_plan.md`).
  - `implementer.py` & `patch_manager.py`: Generates unified diff (`solution.patch`) without mutating `baselines/click` (uses temporary copies / git clean checks).
  - `reviewer.py`: Verifies scope (rejects unrelated files), Python `ast.parse` syntax validity, package import resolution, and full mapped regression pytest execution inside `.venv-baseline`.
- **Outputs:** Per-task `implementation_plan.md`, `solution.patch`, `patch_metadata.json`, `validation_report.json`, plus `reference_generation_report.md`.
- **Validation:** `5/5` patches cleanly apply (`+40` to `+120` lines), `0` unrelated file edits, `0` regression failures.

### 2.5 Phase 5: Automated Test Suite Generation Engine (`benchmark_pipeline.test_suite_generator`)
- **Purpose:** Produce rigorous `pytest` suites that distinguish baseline code (fail) from reference implementations (pass) and survive mutation testing.
- **Inputs:** `generated_tasks.json` + `outputs/reference_implementations/`.
- **Processing:**
  - `requirement_analyzer.py`: Maps every acceptance criterion (`22` total across 5 tasks) to explicit test cases.
  - `pytest_generator.py`: Builds standalone `test_feature.py` + `fail_to_pass.json` + `pass_to_pass.json` + `test_scenarios.json` covering all 7 categories (`happy_path`, `boundary_value`, `invalid_input`, `exception_handling`, `edge_case`, `backward_compatibility`, `integration`).
  - `validator.py`: Executes feature + regression tests on both unmodified baseline (`41/41` feature fail, `0` regression fail) and patched code (`41/41` feature pass, `0` regression fail).
  - `mutation_tester.py`: Injects 2 controlled code mutants per task (10 total) and verifies tests catch all `10/10` (`100%`).
- **Outputs:** Per-task `test_feature.py`, `test_scenarios.json`, `validation_report.json`, `mutation_report.json`, plus `test_quality_report.json` (`10.0/10`) and `.md`.

### 2.6 Phase 6: Harbor Packaging Engine (`benchmark_pipeline.harbor_packager`)
- **Purpose:** Package each task into an official Harbor `0.25.x` self-contained directory.
- **Inputs:** Generated tasks, reference patches, generated tests, baseline tests.
- **Processing:**
  - `instruction_generator.py`: Renders clean Markdown instructions checked by an instruction leak detector (`0` patch/solution leakage).
  - `toml_generator.py` & `dockerfile_generator.py`: Creates Harbor `0.25.0` `task.toml` and reproducible Ubuntu + Python `3.12` + `click @ cf19179e8e2f` `Dockerfile`.
  - `packager.py` & `validator.py`: Writes `solution/reference.patch`, `solution/solve.sh`, `tests/test_feature.py`, `tests/test.sh`, `fail_to_pass.json`, `pass_to_pass.json`, then executes `harbor lint` and `git apply --check`.
- **Outputs:** 5 directories under `outputs/harbor_tasks/<task_id>/` + `harbor_package_validation.json` (`5/5` valid, `0` lint findings).

### 2.7 Phase 7: Harbor NOP & Oracle Evaluation Engine (`benchmark_pipeline.harbor_evaluator`)
- **Purpose:** Prove container reproducibility and dual-polarity grading (`NOP = 0.0`, `Oracle = 1.0`).
- **Inputs:** `outputs/harbor_tasks/*`.
- **Processing:**
  - `runner.py`: Verifies Docker Engine + Harbor `0.25.0`, builds 5 Docker images (`docker build`), and runs `harbor run -p <task> -a nop -k 1 --no-delete -y` and `harbor run -p <task> -a oracle -k 1 --no-delete -y`.
  - `analyzer.py`: Parses Harbor `reward.txt` and verifier `pytest` logs, classifying outcomes into `none`, `expected_nop_feature_failure`, `unexpected_regression_failure`, or `infra_error`.
- **Outputs:** `docker_build_report.json`, `docker_environment_report.json`, `harbor_environment_report.json`, `reward_summary.json`, `task_validation_results.json`, `harbor_validation_report.md`, and complete trial logs under `harbor_jobs/`.

### 2.8 Phase 8: InnoBench AI Dashboard (`dashboard/`)
- **Purpose:** Interactive multi-page telemetry, evaluation, log inspection, and report download platform.
- **Design:** Strict separation of data loading (`services/data_loader.py` with missing/malformed error isolation), KPI aggregation (`evaluation_service.py`), report serialization (`report_service.py`), dark-themed Plotly charts (`components/charts.py`), and 9 specialized pages (`pages/*.py`).
- **Validation:** Verified with 5/5 automated `pytest` + Streamlit `AppTest` checks plus live browser verification on `http://localhost:8501`.
