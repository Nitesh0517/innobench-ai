# Project Audit — InnoBench AI

**Project:** InnoBench AI — *From Repository Intelligence to Verified AI Coding Benchmarks*  
**Base Repository:** `pallets/click` (`tag 8.5.1`)  
**Pinned Base Commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`  
**Audit Date:** 2026-12-05

---

## 1. Executive Audit Summary

All eight engineering phases (`Phases 1–8`) are implemented and verified against real repository artifacts, containerized Harbor `0.25.0` execution results, and an end-to-end automated pytest suite (`21 passed` across `7` test modules). No baseline repository corruption, temporary/backup debris, or leaked API credentials were detected.

Several publication-readiness gaps were identified and targeted during Phase 9:
1. Missing top-level `README.md`, `docs/`, `submission/`, and `.gitignore` inside `Innodata-AI-Hackathon/`.
2. The project directory sits beneath an unrelated ancestor Git worktree rather than owning an isolated `.git` repository with virtual-environment and evaluator-artifact exclusions.
3. Root `pyproject.toml` lists only runtime dependency `pydantic>=2.10` (`streamlit`, `plotly`, `pandas`, and `harbor` live in `dashboard/requirements.txt` and `.venv-harbor` respectively).

---

## 2. Directory & File Inventory Verification

| Directory | File Count | Disk Size (MB) | Audit Status | Notes |
| --- | ---: | ---: | --- | --- |
| `src/` | 55 | 0.40 | Verified | 6 pipeline packages (`repo_analyzer`, `task_generator`, `ref_implementer`, `test_suite_generator`, `harbor_packager`, `harbor_evaluator`) + unified CLI |
| `dashboard/` | 24 | 0.09 | Verified | Streamlit entrypoint, 9 pages, 3 services, 4 UI component modules, CSS, config |
| `tests/` | 7 | 0.04 | Verified | 21 unit, integration, resilience, and `AppTest` tests — all passing |
| `baselines/` | 207 | 7.80 | Verified | Clean shallow/full clone of `pallets/click` (`git status --short` empty, `HEAD == cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) |
| `outputs/` | 464 | 6.62 | Verified | Phase 2–7 JSON/Markdown reports, patches, test suites, Harbor packages, Docker/NOP/Oracle logs |
| `reports/` | 2 | 0.01 | Verified | Phase 1 `baseline_report.json` and `baseline_report.md` |
| `logs/` | 1 | 0.44 | Verified | Phase 1 `baseline_pytest.log` (`2350 passed`, `108 skipped`, `1 xfailed`, exit code `0`) |
| `.venv-baseline/` | 574 | 7.56 | Isolated env | Isolated baseline `pytest 9.2.0` environment (must remain git-ignored) |
| `.venv-harbor/` | 12,492 | 288.57 | Isolated env | Isolated `harbor==0.25.0` environment (must remain git-ignored) |

---

## 3. Verification of Phases 1–8 Artifacts

| Phase | Component | Verified Real Artifact Outcomes |
| --- | --- | --- |
| **Phase 1** | Baseline Setup (`baselines/click`, `reports/baseline_report.*`) | Clean git tree at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`; `2,350 passed`, `0 failed` in `13.48s` (`31,000` stress tests deselected via `pyproject.toml`) |
| **Phase 2** | Repository Analysis (`outputs/repository_analysis/`) | `179` files scanned, `17` Python source modules (`12,706` LOC), `81` classes, `387` methods, `152` top-level functions, `59` test files, `12` extracted features, `6` feature opportunities |
| **Phase 3** | Task Generation (`outputs/task_generation/`) | `5` validated distinct tasks (`5/6` opportunities accepted), mean quality score `9.25/10`, max pairwise overlap `0.0421` (`< 0.45` threshold), provenance `sample_fixture` |
| **Phase 4** | Reference Implementations (`outputs/reference_implementations/`) | `5/5` reference patches cleanly apply to baseline (`0` unrelated files), syntax/import checks pass, regression suites pass cleanly, provenance `manually_authored_fixture` |
| **Phase 5** | Automated Tests (`outputs/generated_tests/`) | `38` structured scenarios across all `7` categories yielding `41` runtime feature tests; `41/41` fail on baseline & pass on reference; `10/10` (`100%`) mutations detected; provenance `deterministic_template` |
| **Phase 6** | Harbor Packaging (`outputs/harbor_tasks/`) | `5/5` Harbor `0.25.x` packages with `instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/`, and `tests/`; `harbor lint` `0` findings; leak-free instructions verified |
| **Phase 7** | Harbor Validation (`outputs/harbor_validation/`) | `5/5` Docker builds (`2.33s–3.35s`), `5/5` NOP trials reward `0.0` (`expected_nop_feature_failure`), `5/5` Oracle trials reward `1.0` (`none` failure category) |
| **Phase 8** | InnoBench AI Dashboard (`dashboard/`) | All 9 Streamlit pages + 3 services pass 5/5 dashboard tests (`AppTest` + security + missing/malformed JSON tests); HTTP `localhost:8501` verified live |

---

## 4. Findings: Hygienes, Risks, and Gaps

### 4.1 Temporary, Duplicate & Generated Artifacts
- **Suspect temporary files (`*tmp*`, `*bak*`, `*copy*`, `*debug*`)**: **None** found outside `.venv*` and `__pycache__`.
- **Execution evidence (`outputs/harbor_validation/harbor_jobs/`)**: Contains `356` files (`5.10 MB`) captured via Harbor `--no-delete` (CLI logs, verifier pytest outputs, Oracle logs, `reward.txt`, `evaluation_summary.json`). **Decision:** Preserved intact because the dashboard Execution Logs page and audit trail rely on these artifacts.

### 4.2 Dependency & Environment Audit
- Root `pyproject.toml` declares `dependencies = ["pydantic>=2.10"]` for the zero-third-party-SDK stdlib pipeline (`ast`, `urllib.request`, `subprocess`, `json`).
- Dashboard dependencies (`streamlit>=1.40.0`, `plotly>=5.24.0`, `pandas>=2.2.0`, `pydantic>=2.10.0`) are separated into `dashboard/requirements.txt`.
- Harbor (`harbor==0.25.0`) requires a separate Python virtual environment (`.venv-harbor`) with Docker Desktop (`29.10.1` CLI / WSL 2 engine) running on Windows 11.
- Missing dependency noted: root `pyproject.toml` does not define `[project.optional-dependencies]` for `dashboard` or `dev` (`pytest`), documented clearly in [installation.md](installation.md).

### 4.3 Security Audit
- **Credentials**: Checked `src/`, `dashboard/`, `outputs/`, and `reports/`. No hardcoded API keys exist; `llm_provider.py` reads `GEMINI_API_KEY`, `GOOGLE_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY` solely from `os.environ`. In `reports/baseline_report.json`, only boolean presence flags are recorded (`False` for all four).
- **Reference Solution Confidentiality**: Page 3 (`AI Task Generation`) and Page 6 (`Harbor Packages`) do not render `solution/reference.patch` or `solution/solve.sh`. Page 4 (`Reference Implementations`) clearly warns that patches are evaluator-only. For public GitHub publication, `.gitignore` recommendations cover whether to exclude evaluator solution artifacts (`outputs/harbor_tasks/*/solution/` and `outputs/reference_implementations/`) depending on benchmark release policy.

### 4.4 Documentation Gaps (Resolved by Phase 9)
Prior to Phase 9, root `README.md`, `docs/*.md`, `submission/*.pptx`, `submission/demo_script.md`, `submission/final_submission_checklist.md`, and `.gitignore` were missing. All have now been authored in Phase 9 without altering any Phase 1–8 pipeline outputs or `baselines/click`.
