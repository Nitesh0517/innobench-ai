# Pipeline Data & Control Flow — InnoBench AI

This document traces the exact artifact flow, CLI entrypoints, and validation gates connecting Phases 1 through 8.

---

## 1. End-to-End Artifact Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    participant CLI as Pipeline CLI
    participant Repo as baselines/click<br/>(cf19179e8e2f)
    participant P2 as repo_analyzer
    participant P3 as task_generator
    participant P4 as ref_implementer
    participant P5 as test_suite_generator
    participant P6 as harbor_packager
    participant P7 as harbor_evaluator<br/>(Docker + Harbor 0.25.0)
    participant UI as dashboard/app.py<br/>(Streamlit UI)

    Repo->>CLI: Phase 1 baseline pytest (2,350 passed)
    CLI->>P2: analyze-repo
    P2->>Repo: AST scan + deps + test map (read-only)
    P2-->>P3: outputs/repository_analysis/analysis_report.json

    CLI->>P3: generate-tasks [--provider auto|fixture]
    P3->>P3: Validate 6 opportunities -> keep 5, score quality & diversity
    P3-->>P4: outputs/task_generation/generated_tasks.json

    CLI->>P4: generate-refs
    P4->>Repo: Apply candidate patches to isolated temp copy + pytest
    P4-->>P5: outputs/reference_implementations/<task_id>/solution.patch

    CLI->>P5: generate-tests
    P5->>Repo: Baseline fail + Reference pass + 10/10 mutation checks
    P5-->>P6: outputs/generated_tests/<task_id>/test_feature.py

    CLI->>P6: package-harbor
    P6->>P6: Emit task.toml, instruction.md, Dockerfile, test.sh, solve.sh
    P6->>P7: Run harbor lint (0 findings) -> outputs/harbor_tasks/

    CLI->>P7: evaluate-harbor
    P7->>P7: docker build (5/5 pass)
    P7->>P7: harbor run -a nop (5/5 reward 0.0)
    P7->>P7: harbor run -a oracle (5/5 reward 1.0)
    P7-->>UI: outputs/harbor_validation/* + outputs/**
```

---

## 2. Stage-by-Stage Gate Criteria & CLI Mapping

| Stage | CLI Command (`pyproject.toml`) | Primary Input(s) | Primary Output(s) | Mandatory Pass Gate |
| --- | --- | --- | --- | --- |
| **Phase 1** | Isolated `.venv-baseline` pytest | Upstream `pallets/click` | `reports/baseline_report.json`, `logs/baseline_pytest.log` | Clean working tree, `exit_code == 0`, pinned 40-char commit hash |
| **Phase 2** | `analyze-repo` (`benchmark_pipeline.cli:main`) | `baselines/click` | `outputs/repository_analysis/*` | Zero unhandled AST crashes; complete module, feature & test inventory |
| **Phase 3** | `generate-tasks` (`task_generator.cli:main`) | `analysis_report.json` | `outputs/task_generation/generated_tasks.json`, `task_quality_report.json` | 5 Pydantic-valid tasks, pairwise overlap `< 0.45`, zero secret leaks |
| **Phase 4** | `generate-refs` (`ref_implementer.cli:main`) | `generated_tasks.json`, baseline files | `outputs/reference_implementations/<tid>/*` | Clean patch apply, AST syntax ok, `0` regression failures, `0` out-of-scope files |
| **Phase 5** | `generate-tests` (`test_suite_generator.cli:main`) | `generated_tasks.json`, reference patches | `outputs/generated_tests/<tid>/*`, `test_quality_report.json` | 100% AC coverage, 7 categories, baseline fail + ref pass, 100% mutations detected |
| **Phase 6** | `package-harbor` (`harbor_packager.cli:main`) | Phases 3–5 artifacts | `outputs/harbor_tasks/<tid>/*`, `harbor_package_validation.json` | All Harbor 0.25.x files present, `harbor lint` passes, zero patch leakage in `instruction.md` |
| **Phase 7** | `evaluate-harbor` (`harbor_evaluator.cli:main`) | `outputs/harbor_tasks/*` | `outputs/harbor_validation/*` (`reward_summary.json`, `task_validation_results.json`) | Docker build passes, `NOP == 0.0` (feature fail / regression pass), `Oracle == 1.0` |
| **Phase 8** | `streamlit run dashboard/app.py` | `outputs/*`, `reports/*` | Live 9-page web UI + CSV/patch/report downloads | `AppTest` 9/9 pages exception-free, security check passed, live HTTP 200 |

---

## 3. Verifier Reward Logic Inside Containers

Every Harbor container executes `tests/test.sh` inside Docker:
1. Runs `pytest /tests/test_feature.py` (copied into container only at verification time, after agent completion).
2. Runs the task's mapped baseline regression subset from `tests/pass_to_pass.json`.
3. Writes `1` to `/logs/verifier/reward.txt` **if and only if** both the feature suite and regression suite exit `0`; otherwise writes `0`.
4. Stores `feature_pytest.log`, `regression_pytest.log`, and `evaluation_summary.json` inside the container verifier logs (`outputs/harbor_validation/harbor_jobs/<task_id>/<agent>/.../verifier/`).
