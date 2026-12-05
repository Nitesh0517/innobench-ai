# Project Structure Reference — InnoBench AI

Root directory: `Innodata-AI-Hackathon/`

---

## 1. Directory Overview

| Path | Responsibility |
| --- | --- |
| `src/benchmark_pipeline/` | Core Phase 2–7 Python packages (`repo_analyzer`, `task_generator`, `ref_implementer`, `test_suite_generator`, `harbor_packager`, `harbor_evaluator`) plus CLI entrypoints |
| `baselines/` | Pinned unmodified baseline target repository (`baselines/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) |
| `outputs/` | Structured Phase 2–7 JSON/Markdown artifacts, generated patches, test suites, Harbor `0.25.x` packages, and Harbor/Docker evaluation logs |
| `reports/` | Phase 1 baseline verification reports (`baseline_report.json`, `baseline_report.md`) |
| `logs/` | Phase 1 baseline pytest execution transcript (`baseline_pytest.log`) |
| `dashboard/` | Phase 8 **InnoBench AI** multi-page Streamlit telemetry web application |
| `tests/` | Automated pytest suite covering pipeline phases, security, resilience, and dashboard UI |
| `docs/` | Phase 9 architecture, installation, reproducibility, evaluation, security, audit, and structure docs |
| `submission/` | Phase 9 hackathon pitch deck (`.pptx`), speaker notes, 5–7 minute live demo script, and submission checklist |
| `.venv-baseline/` | Isolated Python environment running baseline Click tests (`pytest 9.2.0`) |
| `.venv-harbor/` | Isolated Python environment hosting `harbor==0.25.0` CLI |

---

## 2. Clean Repository File Tree

```text
Innodata-AI-Hackathon/
├── .gitignore
├── README.md
├── pyproject.toml
├── logs/
│   └── baseline_pytest.log
├── reports/
│   ├── baseline_report.json
│   └── baseline_report.md
├── baselines/
│   └── click/                               # Unmodified pallets/click @ cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
├── src/
│   └── benchmark_pipeline/
│       ├── __init__.py
│       ├── cli.py                           # analyze-repo entrypoint
│       ├── repo_analyzer/                   # Phase 2: Scanner, AST, deps, features, opportunities
│       │   ├── __init__.py
│       │   ├── ast_analyzer.py
│       │   ├── dependency_analyzer.py
│       │   ├── engine.py
│       │   ├── feature_extractor.py
│       │   ├── models.py
│       │   ├── opportunity_discoverer.py
│       │   ├── report_generator.py
│       │   ├── scanner.py
│       │   └── test_analyzer.py
│       ├── task_generator/                  # Phase 3: LLM abstraction, diversity, quality scoring
│       │   ├── __init__.py
│       │   ├── cli.py
│       │   ├── context_builder.py
│       │   ├── diversity_engine.py
│       │   ├── generator.py
│       │   ├── llm_provider.py
│       │   ├── models.py
│       │   ├── opportunity_validator.py
│       │   ├── quality_scorer.py
│       │   └── sample_fixtures.py
│       ├── ref_implementer/                 # Phase 4: Context, plan, patch, scope/regression review
│       │   ├── __init__.py
│       │   ├── cli.py
│       │   ├── context_retriever.py
│       │   ├── implementer.py
│       │   ├── models.py
│       │   ├── patch_manager.py
│       │   ├── pipeline.py
│       │   ├── planner.py
│       │   └── reviewer.py
│       ├── test_suite_generator/            # Phase 5: AC mapping, 7-category pytest, mutation testing
│       │   ├── __init__.py
│       │   ├── cli.py
│       │   ├── models.py
│       │   ├── mutation_tester.py
│       │   ├── pipeline.py
│       │   ├── pytest_generator.py
│       │   ├── requirement_analyzer.py
│       │   ├── scorer.py
│       │   └── validator.py
│       ├── harbor_packager/                 # Phase 6: Harbor 0.25.x packager & harbor lint validator
│       │   ├── __init__.py
│       │   ├── cli.py
│       │   ├── dockerfile_generator.py
│       │   ├── instruction_generator.py
│       │   ├── models.py
│       │   ├── packager.py
│       │   ├── pipeline.py
│       │   ├── toml_generator.py
│       │   └── validator.py
│       └── harbor_evaluator/                # Phase 7: Docker build, NOP & Oracle evaluation & analysis
│           ├── __init__.py
│           ├── analyzer.py
│           ├── cli.py
│           ├── models.py
│           ├── pipeline.py
│           └── runner.py
├── outputs/
│   ├── repository_analysis/                 # analysis_report.json/.md, repository_manifest.json
│   ├── task_generation/                     # generated_tasks.json, task_quality_report.json, etc.
│   ├── reference_implementations/           # 5 task folders + reference_generation_report.md
│   ├── generated_tests/                     # 5 task folders (41 feature tests) + test_quality_report.json/.md
│   ├── harbor_tasks/                        # 5 Harbor 0.25.x task packages + harbor_package_validation.json/.md
│   └── harbor_validation/                   # Docker build, NOP/Oracle rewards, harbor_jobs/ execution logs
├── dashboard/                               # Phase 8: InnoBench AI Streamlit App
│   ├── .streamlit/config.toml
│   ├── README.md
│   ├── requirements.txt
│   ├── app.py
│   ├── styles/main.css
│   ├── components/
│   │   ├── charts.py
│   │   ├── metrics.py
│   │   ├── sidebar.py
│   │   └── tables.py
│   ├── services/
│   │   ├── data_loader.py
│   │   ├── evaluation_service.py
│   │   └── report_service.py
│   └── pages/
│       ├── overview.py
│       ├── repository.py
│       ├── task_generation.py
│       ├── reference_implementations.py
│       ├── test_intelligence.py
│       ├── harbor_packages.py
│       ├── evaluation.py
│       ├── execution_logs.py
│       └── reports.py
├── tests/
│   ├── test_dashboard.py
│   ├── test_harbor_evaluator.py
│   ├── test_harbor_packager.py
│   ├── test_ref_implementer.py
│   ├── test_repo_analyzer.py
│   ├── test_task_generator.py
│   └── test_test_suite_generator.py
├── docs/
│   ├── architecture.md
│   ├── benchmark_evaluation.md
│   ├── installation.md
│   ├── pipeline_flow.md
│   ├── project_audit.md
│   ├── project_structure.md
│   ├── reproducibility.md
│   ├── security_and_limitations.md
│   └── troubleshooting.md
└── submission/
    ├── InnoBench_AI_Hackathon_Presentation.pptx
    ├── demo_script.md
    ├── final_submission_checklist.md
    └── presentation_notes.md
```
