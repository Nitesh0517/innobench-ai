# Hack2skill Portal Submission Pack — Track 1: Coding Task Factory

**Event:** Innodata Frontier AI Hackathon 2026  
**Track:** Track 1 — Coding Task Factory  
**Reference Briefing Inspected:** `https://www.youtube.com/watch?v=X6lTYulY04M` (*Innodata AI Hackathon | Intro & Problem Statement Explainer Session*, Hack2skill)  
**Project Name:** **InnoBench AI** — *From Repository Intelligence to Verified AI Coding Benchmarks*

---

## 1. Compliance Audit vs Official Video Rules (`X6lTYulY04M`)

| Judging Criterion / Rule | Weight | InnoBench AI Status | Verified Evidence in Repo |
| --- | ---: | --- | --- |
| **Working Implementation & Repeatability** (Reusable factory pipeline, no hardcoded single-task shortcuts, transparent provenance) | **25%** | ✅ Verified | `src/benchmark_pipeline/` 6 modular CLI packages (`analyze-repo`, `generate-tasks`, `generate-refs`, `generate-tests`, `package-harbor`, `evaluate-harbor`), supporting arbitrary Python repos via `--provider auto` (`GEMINI_API_KEY`/`OPENAI_API_KEY`/`ANTHROPIC_API_KEY`) + deterministic fixture fallback transparently labeled |
| **Validity & Validation Evidence** (3-part proof: unmodified repo passes, patched feature passes, unpatched fails feature checks) | **25%** | ✅ Verified | Phase 1: `2,350 passed`; Phase 5: `41/41` fail on baseline & `41/41` pass on reference + `10/10` (`100%`) mutations killed; Phase 7 Harbor `0.25.0` Docker: `5/5` NOP=`0.0`, `5/5` Oracle=`1.0` |
| **Meaningful Task Variation** (Diverse distinct tasks, not trivial tweaks) | **20%** | ✅ Verified | 5 genuinely distinct tasks across `click.types`, `click.formatting`, `click.core`, `click.shell_completion`, and `click.testing`; max pairwise Jaccard overlap **`0.0421`** (`< 0.45` threshold); mean quality **`9.25/10`** |
| **Originality & Engineering Judgment** (Architecture, guardrails, leak checks, mutation testing) | **15%** | ✅ Verified | AST static engine (`0` errors), instruction leak detector (`5/5` leak-free), scope guard (`0` unrelated files touched), evaluator-only solution isolation |
| **Practical Impact & Communication** (Interactive analytics UI, audit reports, live demo clarity) | **15%** | ✅ Verified | 9-page **InnoBench AI** Streamlit dashboard (`dashboard/app.py`), 19 downloadable reports, 15-slide pitch deck (`submission/InnoBench_AI_Hackathon_Presentation.pptx`), and demo script |

---

## 2. Ready-to-Paste Hack2skill Portal Fields

### Prototype Brief *(Copy & Paste)*
> **InnoBench AI** (*From Repository Intelligence to Verified AI Coding Benchmarks*) is an automated, reusable coding-benchmark factory built for Track 1 (Coding Task Factory). Rather than hand-authoring fragile benchmark prompts, InnoBench AI runs an 8-phase deterministic + LLM-capable pipeline on any pinned Python repository (`pallets/click` @ `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` baseline with `2,350` passing tests):
>
> 1. **Static AST & Test Intelligence (`analyze-repo`):** Scans repository layout, parses Python AST (`179` files, `12,706` source LOC, `81` classes, `0` parse errors), maps test coverage, and discovers grounded extension opportunities.
> 2. **Diverse Task Synthesis (`generate-tasks`):** Generates 5 distinct, Pydantic-validated feature-development tasks (`9.25/10` mean quality, max pairwise lexical overlap `0.0421 < 0.45`) using a provider-independent LLM interface (Gemini/OpenAI/Anthropic) with transparent fixture fallback when no API key is set.
> 3. **Reference Implementation & Guardrails (`generate-refs`):** Produces minimal, scope-checked unified diffs (`+40` to `+120` lines) verified against full local regression suites (`0` broken tests, unmodified baseline tree).
> 4. **Mutation-Verified Test Generation (`generate-tests`):** Synthesizes `41` runtime pytest feature cases across all 7 validation categories (`100%` AC coverage) proven to fail on the baseline (`41/41`), pass on reference patches (`41/41`), and catch `10/10` (`100%`) controlled code mutations.
> 5. **Harbor `0.25.0` Packaging & Dual-Polarity Container Execution (`package-harbor` + `evaluate-harbor`):** Builds `5/5` `harbor lint`-clean, leak-free packages (`instruction.md`, `task.toml`, `environment/Dockerfile`, evaluator-only `solution/`, `tests/`), executes Docker builds (`5/5`), and proves strict reward separation: **NOP = `0.0` (`5/5`)** vs **Oracle = `1.0` (`5/5`)**.
> 6. **Interactive Telemetry Platform (`dashboard/app.py`):** A 9-page dark-enterprise Streamlit dashboard backed strictly by real artifacts (`outputs/`, `reports/`) for auditing tasks, logs, diffs, and downloadable reports (`21/21` automated pytest checks passing).

### Technology Stack *(Copy & Paste)*
`Python 3.14 / 3.12`, `Pydantic v2`, `Python AST & tomllib`, `Pytest 9`, `Controlled Mutation Testing`, `Docker Desktop (WSL 2 Linux Engine)`, `Harbor CLI 0.25.0`, `Provider-Independent LLM REST Client (Google Gemini / OpenAI / Anthropic + Offline Fixture)`, `Streamlit`, `Plotly`, `Pandas`, `Git`

### Public GitHub Repository Link
```text
https://github.com/Nitesh0517/innobench-ai
```
*(Verified **Public** on GitHub with complete `src/`, `outputs/`, `reports/`, `dashboard/`, `tests/`, `docs/`, and `submission/` directories.)*

---

## 3. Mandatory Action Items Before Clicking "Submit" on Hack2skill

1. **MANDATORY Official Hack2skill PPT Template (`submission` / `resources` tab):**
   - In the briefing (`28:18`–`32:00`), Hack2skill organizers explicitly require using the **official PPT template** provided inside the **Submission / Resources** tab on `hack2skill.com` (do not submit an arbitrary template alone!).
   - **Action:** Download the official Hack2skill `.pptx` template from the Resources/Submission tab. You already have all 15 finished slides & charts in `submission/InnoBench_AI_Hackathon_Presentation.pptx` (and `submission/presentation_notes.md`) — copy our content into that official template (or upload the official `.pptx` template to our workspace so we can transfer everything into it automatically).
2. **Record & Upload Demo Video (3–5 minutes):**
   - Hack2skill requires a **Demo Video Link** (e.g., Unlisted YouTube or publicly accessible Google Drive link).
   - **Exact Recording Flow (using live UI + terminal):**
     1. `[0:00–0:35]` Show **Executive Overview** (`http://localhost:8501` or deployed Render URL) — point out `pallets/click`, `179` files, `5` tasks, `41` feature tests, `10/10` mutations, `5/5` Harbor & Docker, `NOP 0.0` vs `Oracle 1.0`.
     2. `[0:35–1:15]` Click **Repository Intelligence** & **AI Task Generation** — show AST extraction, task quality chart (`9.25/10`), and low pairwise overlap (`0.0421`).
     3. `[1:15–2:00]` Click **Test Intelligence** & **Harbor Packages** — highlight 7-category coverage, `10/10` mutant kills, `instruction.md` leak-freedom, and `harbor lint` `0` findings.
     4. `[2:00–2:45]` Click **NOP vs Oracle Evaluation** & **Execution Logs** — filter logs live and show real Docker build + verifier pytest reward separation (`0.0` vs `1.0`).
     5. `[2:45–3:20]` Switch to terminal: run `git -C baselines/click status --short` (proving untouched baseline) and `pytest tests/test_dashboard.py -v` (`5 passed`).
3. **Optional Live Deployed App URL (via Render):**
   - Repository root already includes `requirements.txt`, `.streamlit/config.toml`, and `render.yaml` for 1-click deployment on https://dashboard.render.com (`innobench-ai.onrender.com`).
