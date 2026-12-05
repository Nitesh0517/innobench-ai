# InnoBench AI — Presentation Outline & Speaker Notes

**Deck File:** `submission/InnoBench_AI_Hackathon_Presentation.pptx` (15 slides, 16:9 widescreen)

---

### Slide 1 — Title: InnoBench AI
- **Headline:** InnoBench AI — *From Repository Intelligence to Verified AI Coding Benchmarks*
- **Key Visual:** Dark navy/cyan hero branding card + summary pill strip (`pallets/click @ cf19179e8e2f` | `5 Harbor 0.25.0 Tasks` | `41 Feature Tests` | `100% Mutation Detection`).
- **Speaker Notes:** Introduce InnoBench AI for the Innodata AI Hackathon 2026: an automated system converting a real open-source codebase into containerized, tamper-resistant, verified coding agent benchmarks.

### Slide 2 — Problem Statement
- **Core Idea:** AI coding agents improve quickly, yet high-integrity repository-level coding benchmarks remain slow, brittle, and expensive to create by hand.
- **Speaker Notes:** Manual benchmark curation cannot keep pace with evolving libraries and often lacks automated checks for task overlap, regression safety, or grading integrity.

### Slide 3 — Existing Challenges in AI Coding Benchmark Evaluation
- **4 Challenge Cards:** Overlapping Tasks, Weak/Unchecked Tests, Instruction/Solution Leakage, Environment Drift on Local Machines.
- **Speaker Notes:** Highlight why naive pass/fail test scripts fail benchmark science: tests might pass on broken code (weak mutants), break existing features, or run differently across Windows/Linux machines.

### Slide 4 — Our Proposed Solution: InnoBench AI
- **Core Idea:** An 8-phase deterministic + AI-capable pipeline turning a pinned repository commit into verified Harbor `0.25.0` task packages with dual NOP/Oracle proof.
- **Speaker Notes:** Contrast ad-hoc prompting with our end-to-end gated workflow that guarantees every benchmark task starts failing (`NOP = 0.0`) and becomes solvable (`Oracle = 1.0`).

### Slide 5 — System Architecture (End-to-End Pipeline)
- **Visual:** Clean 8-stage horizontal/layered pipeline flow (`Baseline` -> `AST Engine` -> `Task Gen` -> `Ref Patch` -> `Tests + Mut` -> `Harbor Pkg` -> `Docker NOP/Oracle` -> `Streamlit UI`).
- **Speaker Notes:** Walk top-to-bottom through clean data contracts (`outputs/*/`) and non-modification guarantee on `baselines/click`.

### Slide 6 — Repository Intelligence Engine (Phase 2)
- **Metrics Shown:** `179` scanned files, `17` Python modules (`12,706` LOC), `81` classes, `387` methods, `59` test files, `12` extracted features, `6` feature opportunities, `0` AST parse errors.
- **Speaker Notes:** Emphasize Python `ast` static extraction + source-to-test mapping without touching `baselines/click`.

### Slide 7 — Automated Task Generation & Diversity (Phase 3)
- **Visual:** Chart/table of all 5 generated tasks (`click_key_value_param_type`, `click_cli_schema_export`, `click_declarative_option_constraints`, `click_nushell_completion_backend`, `click_runner_result_telemetry`) with quality scores (`9.12`–`9.39`, mean `9.25/10`) and max pairwise overlap (`0.0421 < 0.45`).
- **Speaker Notes:** Explicitly note that `llm_provider.py` supports Gemini/OpenAI/Anthropic REST APIs cleanly while the verified offline run transparently logged `sample_fixture` mode.

### Slide 8 — Reference Implementations & Baseline Regression Verification (Phase 4)
- **Visual:** Per-task patch sizes (`+40` to `+120` lines) and mapped local regression pass counts (`272`, `1023`, `1280`, `241`, `883`) — all `5/5` clean git apply, `0` unrelated edits.
- **Speaker Notes:** Explain scope review, AST syntax gating, and why reference patches stay strictly evaluator-only.

### Slide 9 — Automated Test Intelligence & Mutation Validation (Phase 5)
- **Visual:** Embedded matplotlib charts from real JSON: 7-category scenario distribution (`38` scenarios -> `41` runtime feature tests) + `10/10` (`100.0%`) controlled mutation detection.
- **Speaker Notes:** Explain why mutation testing matters: baseline fail (`41/41`) + reference pass (`41/41`) + `10/10` mutant kills proves tests actually exercise the new semantics.

### Slide 10 — Harbor 0.25.x Packaging & Leak Prevention (Phase 6)
- **Visual:** Canonical Harbor package anatomy (`instruction.md`, `task.toml`, `environment/Dockerfile`, evaluator-only `solution/`, `tests/`) + `5/5` `harbor lint` `0` findings.
- **Speaker Notes:** Walk through how `instruction.md` passes automated patch-leak verification before container execution.

### Slide 11 — Containerized NOP vs Oracle Evaluation (Phase 7)
- **Visual:** Embedded matplotlib grouped bar chart comparing NOP (`0.0` reward, `5/5`) vs Oracle (`1.0` reward, `5/5`) plus Docker build timings (`2.33s`–`3.35s`).
- **Speaker Notes:** Explain dual-polarity verification inside isolated Ubuntu Linux containers running via Docker Desktop / WSL 2 and Harbor `0.25.0`.

### Slide 12 — Live Dashboard: InnoBench AI (Phase 8)
- **Visual:** Overview of the 9 Streamlit pages (`Executive Overview`, `Repository Intelligence`, `Task Gen`, `Reference Implementations`, `Test Intelligence`, `Harbor Packages`, `NOP vs Oracle Evaluation`, `Execution Logs`, `Report Center`).
- **Speaker Notes:** Note verified AppTest checks (no exceptions, graceful missing/malformed JSON isolation, no credential/patch leaks).

### Slide 13 — Quantitative Results & Engineering Verification
- **Scorecard:** `2,350` baseline tests passing, `9.25/10` task quality, `41` feature tests, `100%` mutations killed, `5/5` Harbor lint clean, `5/5` Docker builds, `5/5` NOP `0.0`, `5/5` Oracle `1.0`, `21/21` repo pytest tests passing.
- **Speaker Notes:** Every metric on screen is directly backed by real JSON files and container logs under `outputs/`.

### Slide 14 — Security, Limitations & Future Scope
- **Bullets:** Zero hardcoded keys, evaluator-only solution isolation, transparent fixture vs LLM provenance, Python-only AST scope, roadmap for evaluating frontier LLM agents inside Harbor `0.25.0` and multi-language AST analyzers.
- **Speaker Notes:** Be candid with judges about current scope and how the modular pipeline extends immediately to live agents.

### Slide 15 — Conclusion & Demo Invitation
- **Key Takeaway:** InnoBench AI delivers end-to-end, reproducible, container-verified AI coding benchmarks — ready to run today.
- **Speaker Notes:** Transition directly into the 5–7 minute live CLI + Streamlit demonstration.
