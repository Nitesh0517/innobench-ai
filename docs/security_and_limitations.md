# Security & Limitations

---

## 1. Security Controls

### 1.1 API Key & Environment Variable Protection
- `src/benchmark_pipeline/task_generator/llm_provider.py` resolves `GEMINI_API_KEY`, `GOOGLE_API_KEY`, `OPENAI_API_KEY`, and `ANTHROPIC_API_KEY` exclusively via `os.environ.get(...)`.
- Credentials are **never** hardcoded, serialized into `outputs/`, or printed in logs. Only boolean availability checks (`env_vars_checked`) appear in metadata (`baseline_report.json`).
- `tests/test_dashboard.py` injects a synthetic `SUPER_SECRET_API_KEY_987654` into environment variables during `AppTest` verification and asserts zero leakage across all 9 dashboard pages.
- `.gitignore` excludes `.env` and `*.env` files so local developer credentials cannot be committed accidentally.

### 1.2 Reference Solution & Test Confidentiality
- Harbor `0.25.x` keeps `solution/reference.patch`, `solution/solve.sh`, and `tests/` hidden from the evaluated agent during runtime; `tests/` is mounted only after agent execution finishes.
- On the **InnoBench AI Dashboard**:
  - **Page 3 (`AI Task Generation`)** displays only problem statements, functional requirements, acceptance criteria, and quality scores.
  - **Page 6 (`Harbor Packages`)** inspects `instruction.md`, `task.toml`, `Dockerfile`, and `tests/test.sh` while explicitly omitting `solution/reference.patch` and `solution/solve.sh`.
  - **Page 4 (`Reference Implementations`)** displays an explicit **`EVALUATOR-ONLY ARTIFACTS`** banner and is separated strictly for benchmark auditing.
- `tests/test_dashboard.py` programmatically verifies that no reference patch snippet leaks onto Pages 3 or 6.
- `src/benchmark_pipeline/harbor_packager/validator.py` runs automated leak detection verifying `instruction.md` contains zero patch hunks or test code (`5/5` passed).

### 1.3 Baseline Repository Integrity
- `baselines/click` is treated strictly as read-only across Phases 2–8 (`git status --short` verified clean at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
- Patch application checks, regression runs, and mutation experiments run inside temporary git clones/worktrees or isolated Docker containers.

### 1.4 Container Isolation & Untrusted Execution Risk
- Every Harbor NOP and Oracle trial runs inside a non-privileged Ubuntu Linux Docker container (`harbor==0.25.0`), preventing benchmark scripts from mutating the Windows host filesystem.
- If live AI agents or LLMs are later evaluated against these benchmarks, untrusted agent-generated patches run strictly inside Harbor containers rather than on the host machine.

---

## 2. Known Limitations & Constraints

1. **Recorded Fixture vs Live LLM Execution Provenance:**
   - Although `llm_provider.py` and `implementer.py` support Gemini, OpenAI, and Anthropic REST APIs, no live LLM API keys were present during pipeline generation (`Phase 3` ran in `sample_fixture` mode, `Phase 4` in `manually_authored_fixture` mode, and `Phase 5` in `deterministic_template` mode). Live LLM generation quality across arbitrary repositories remains subject to API model behavior and rate limits.
2. **LLM Dependency for Arbitrary Non-Fixture Repositories:**
   - The deterministic fixture bundle (`sample_fixtures.py`) is specific to `pallets/click`. Applying the pipeline to a *new* arbitrary Python repository requires setting a valid LLM API key (`GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`) for `--provider auto`.
3. **Python-Only Static Analyzer:**
   - Phase 2 `ast_analyzer.py` relies on Python's stdlib `ast` module and `pyproject.toml` parsing; non-Python repositories (JS/TS, Go, Rust) are outside the current analyzer scope.
4. **Docker & WSL 2 Requirement on Windows:**
   - Harbor `0.25.0` container builds and NOP/Oracle executions require Docker Desktop (`desktop-linux` context) and an updated WSL 2 kernel; without an active Docker daemon, Phase 7 stops gracefully after `docker_environment_report.json` verification.
5. **Dual Evaluation Scope:**
   - Phase 7 validated deterministic `nop` (do-nothing baseline -> `0.0`) and `oracle` (reference solution -> `1.0`) agents. Evaluating external LLM coding agents (e.g., Claude Code, Codex, SWE-agent) is supported by Harbor `0.25.0` but not included in Phase 7 runs.
6. **Public GitHub Release Note on Reference Solutions:**
   - In open benchmark evaluation competitions, publishing `solution/reference.patch` publicly allows agents trained/prompted with GitHub web search to contaminate scores. Our `.gitignore` clearly documents how to keep evaluator solutions private vs included for hackathon grading review.
