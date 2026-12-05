"""Modules 2, 5, 6, 9: Harbor 0.25.x Task Package Assembler."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from benchmark_pipeline.harbor_packager.dockerfile_generator import render_dockerfile
from benchmark_pipeline.harbor_packager.instruction_generator import render_instruction_md
from benchmark_pipeline.harbor_packager.toml_generator import render_task_toml
from benchmark_pipeline.task_generator.models import FeatureTaskSpec


def _write_lf(path: Path, content: str) -> None:
    """Write text with strict LF line endings for Linux container compatibility."""
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = content.replace("\r\n", "\n")
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(normalized)


def render_solve_sh() -> str:
    """Render Harbor 0.25.x OracleAgent solution/solve.sh script."""
    return (
        "#!/bin/bash\n"
        "set -euo pipefail\n"
        "cd /app\n"
        "git apply --check /solution/reference.patch\n"
        "git apply /solution/reference.patch\n"
    )


def render_test_sh() -> str:
    """Render Harbor 0.25.x Verifier tests/test.sh script using offline pre-baked pytest."""
    return (
        "#!/bin/bash\n"
        "set -u\n"
        "mkdir -p /logs/verifier\n"
        "cd /app\n"
        "cp /tests/test_feature.py /app/tests/test_feature.py\n"
        "\n"
        "python -m pytest -p no:cacheprovider -v --tb=short tests/test_feature.py "
        "> /logs/verifier/feature_pytest.log 2>&1\n"
        "FEATURE_EXIT=$?\n"
        "\n"
        "P2P_FILES=$(python -c 'import json; print(\" \".join(json.load(open(\"/tests/pass_to_pass.json\"))[\"test_files\"]))')\n"
        "python -m pytest -p no:cacheprovider -v --tb=short $P2P_FILES "
        "> /logs/verifier/regression_pytest.log 2>&1\n"
        "REG_EXIT=$?\n"
        "\n"
        "if [ \"$FEATURE_EXIT\" -eq 0 ] && [ \"$REG_EXIT\" -eq 0 ]; then\n"
        "    echo \"1\" > /logs/verifier/reward.txt\n"
        "else\n"
        "    echo \"0\" > /logs/verifier/reward.txt\n"
        "fi\n"
        "\n"
        "python -c '\n"
        "import json, sys\n"
        "f_exit = int(sys.argv[1])\n"
        "r_exit = int(sys.argv[2])\n"
        "payload = {\n"
        "    \"reward\": 1 if (f_exit == 0 and r_exit == 0) else 0,\n"
        "    \"feature_exit_code\": f_exit,\n"
        "    \"regression_exit_code\": r_exit,\n"
        "}\n"
        "with open(\"/logs/verifier/evaluation_summary.json\", \"w\", encoding=\"utf-8\") as fh:\n"
        "    json.dump(payload, fh, indent=2, sort_keys=True)\n"
        "' \"$FEATURE_EXIT\" \"$REG_EXIT\"\n"
        "\n"
        "exit 0\n"
    )


def package_single_task(
    task: FeatureTaskSpec,
    ref_task_dir: Path,
    tests_task_dir: Path,
    dest_task_dir: Path,
) -> Path:
    """Assemble a complete Harbor 0.25.x task directory from Phase 3-5 outputs."""
    dest_task_dir.mkdir(parents=True, exist_ok=True)
    env_dir = dest_task_dir / "environment"
    sol_dir = dest_task_dir / "solution"
    tst_dir = dest_task_dir / "tests"
    env_dir.mkdir(parents=True, exist_ok=True)
    sol_dir.mkdir(parents=True, exist_ok=True)
    tst_dir.mkdir(parents=True, exist_ok=True)

    # 1. Agent instruction.md (no solution or test leaks)
    _write_lf(dest_task_dir / "instruction.md", render_instruction_md(task))

    # 2. Docker environment/Dockerfile
    _write_lf(env_dir / "Dockerfile", render_dockerfile(task.base_commit))

    # 3. Solution packager: solution/reference.patch + solution/solve.sh
    src_patch = ref_task_dir / "solution.patch"
    if not src_patch.is_file():
        raise FileNotFoundError(f"Missing Phase 4 patch: {src_patch}")
    patch_text = src_patch.read_text(encoding="utf-8")
    _write_lf(sol_dir / "reference.patch", patch_text)
    _write_lf(sol_dir / "solve.sh", render_solve_sh())

    # 4. Test packager: test_feature.py, fail_to_pass.json, pass_to_pass.json, test.sh
    for fname in ("test_feature.py", "fail_to_pass.json", "pass_to_pass.json"):
        src_file = tests_task_dir / fname
        if not src_file.is_file():
            raise FileNotFoundError(f"Missing Phase 5 test artifact: {src_file}")
        _write_lf(tst_dir / fname, src_file.read_text(encoding="utf-8"))
    _write_lf(tst_dir / "test.sh", render_test_sh())

    # 5. Harbor 0.25.x task.toml
    f2p_data = json.loads((tst_dir / "fail_to_pass.json").read_text(encoding="utf-8"))
    p2p_data = json.loads((tst_dir / "pass_to_pass.json").read_text(encoding="utf-8"))
    toml_text = render_task_toml(
        task,
        fail_to_pass_count=len(f2p_data.get("test_node_ids", [])),
        pass_to_pass_count=len(p2p_data.get("test_files", [])),
    )
    _write_lf(dest_task_dir / "task.toml", toml_text)

    return dest_task_dir


def build_harbor_commands(task_dir: Path, jobs_root: Path) -> tuple[str, str]:
    """Build Harbor 0.25.x NOP and ORACLE commands for Phase 7 execution."""
    task_name = task_dir.name
    task_str = task_dir.as_posix()
    nop_out = (jobs_root / task_name / "nop").as_posix()
    oracle_out = (jobs_root / task_name / "oracle").as_posix()
    nop_cmd = f"harbor run -p {task_str} -a nop -k 1 -o {nop_out} --no-delete -y"
    oracle_cmd = f"harbor run -p {task_str} -a oracle -k 1 -o {oracle_out} --no-delete -y"
    return nop_cmd, oracle_cmd
