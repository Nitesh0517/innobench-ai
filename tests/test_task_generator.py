"""Unit and integration tests for the Phase 3 AI Task Generation Engine."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from benchmark_pipeline.task_generator.context_builder import build_repository_context
from benchmark_pipeline.task_generator.diversity_engine import evaluate_and_filter_diversity
from benchmark_pipeline.task_generator.generator import TaskGenerationPipeline
from benchmark_pipeline.task_generator.llm_provider import AnthropicProvider
from benchmark_pipeline.task_generator.llm_provider import FixtureLLMProvider
from benchmark_pipeline.task_generator.llm_provider import GeminiProvider
from benchmark_pipeline.task_generator.llm_provider import LLMProvider
from benchmark_pipeline.task_generator.llm_provider import LLMTransientError
from benchmark_pipeline.task_generator.llm_provider import MalformedLLMResponseError
from benchmark_pipeline.task_generator.llm_provider import MissingAPIKeyError
from benchmark_pipeline.task_generator.llm_provider import OpenAIProvider
from benchmark_pipeline.task_generator.models import FeatureTaskSpec
from benchmark_pipeline.task_generator.models import TaskGenerationLLMOutput
from benchmark_pipeline.task_generator.opportunity_validator import validate_opportunities
from benchmark_pipeline.task_generator.sample_fixtures import CLICK_BASE_COMMIT
from benchmark_pipeline.task_generator.sample_fixtures import VALIDATED_CLICK_TASKS_PAYLOAD

REPO_ROOT = Path(__file__).resolve().parents[1]
CLICK_BASELINE = REPO_ROOT / "baselines" / "click"
ANALYSIS_DIR = REPO_ROOT / "outputs" / "repository_analysis"


class _FlakyProvider(LLMProvider):
    """Test helper provider simulating transient failures before valid JSON."""

    provider_name = "mock"

    def __init__(self, responses: list[object]) -> None:
        super().__init__(model="mock-model", max_retries=2, backoff_seconds=0.0)
        self._responses = list(responses)
        self.calls = 0

    def _invoke_raw(self, prompt: str, response_schema: type) -> str:
        item = self._responses[self.calls]
        self.calls += 1
        if isinstance(item, Exception):
            raise item
        return str(item)


def test_task_schema_validation_rejects_bad_commit_and_short_fields() -> None:
    """FeatureTaskSpec enforces 40-char hex commit hash and required non-empty fields."""
    valid_dict = copy.deepcopy(VALIDATED_CLICK_TASKS_PAYLOAD["tasks"][0])
    spec = FeatureTaskSpec.model_validate(valid_dict)
    assert spec.base_commit == CLICK_BASE_COMMIT

    bad_commit = copy.deepcopy(valid_dict)
    bad_commit["base_commit"] = "not-a-40-char-sha1"
    with pytest.raises(ValidationError):
        FeatureTaskSpec.model_validate(bad_commit)

    missing_reqs = copy.deepcopy(valid_dict)
    missing_reqs["functional_requirements"] = ["only one"]
    with pytest.raises(ValidationError):
        FeatureTaskSpec.model_validate(missing_reqs)


def test_malformed_llm_responses_and_retry_recovery() -> None:
    """Provider rejects invalid JSON/schema and retries transient errors gracefully."""
    bad_json_provider = FixtureLLMProvider(raw_response="{not valid json", max_retries=0)
    with pytest.raises(MalformedLLMResponseError):
        bad_json_provider.generate_structured("prompt", TaskGenerationLLMOutput)

    bad_schema_provider = FixtureLLMProvider(raw_response='{"tasks": []}', max_retries=0)
    with pytest.raises(MalformedLLMResponseError):
        bad_schema_provider.generate_structured("prompt", TaskGenerationLLMOutput)

    flaky = _FlakyProvider(
        [
            LLMTransientError("429 rate limit"),
            json.dumps(VALIDATED_CLICK_TASKS_PAYLOAD),
        ]
    )
    parsed, meta = flaky.generate_structured("prompt", TaskGenerationLLMOutput)
    assert len(parsed.tasks) == 5
    assert meta.attempts == 2
    assert meta.provider == "mock"


def test_missing_api_keys_raise_explicit_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    """Live providers raise MissingAPIKeyError when env vars are unset."""
    for var in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    with pytest.raises(MissingAPIKeyError):
        GeminiProvider()
    with pytest.raises(MissingAPIKeyError):
        OpenAIProvider()
    with pytest.raises(MissingAPIKeyError):
        AnthropicProvider()


def test_duplicate_task_detection_and_diversity_engine() -> None:
    """Diversity engine rejects reworded/duplicate tasks and accepts 5 distinct ones."""
    tasks = [
        FeatureTaskSpec.model_validate(t)
        for t in VALIDATED_CLICK_TASKS_PAYLOAD["tasks"]
    ]
    accepted, report = evaluate_and_filter_diversity(tasks, overlap_threshold=0.45)
    assert len(accepted) == 5
    assert report.diversity_passed is True
    assert report.total_pairs_evaluated == 10
    assert report.max_pair_overlap < 0.45

    # Inject a near-duplicate reworded copy of task 0 with a different task_id & opportunity_id
    dup = copy.deepcopy(VALIDATED_CLICK_TASKS_PAYLOAD["tasks"][0])
    dup["task_id"] = "click_key_value_duplicate"
    dup["opportunity_id"] = "opp_other_duplicate_test"
    dup["feature_title"] = "KeyValue Delimited Pair Type for CLI Options"
    dup_spec = FeatureTaskSpec.model_validate(dup)

    filtered, dup_report = evaluate_and_filter_diversity(
        [*tasks, dup_spec], overlap_threshold=0.45
    )
    assert len(filtered) == 5
    assert len(dup_report.rejected_candidates) == 1
    assert dup_report.rejected_candidates[0].rejected_task_id == "click_key_value_duplicate"
    assert dup_report.rejected_candidates[0].conflicting_task_id == "click_key_value_param_type"


@pytest.mark.skipif(
    not (CLICK_BASELINE.is_dir() and ANALYSIS_DIR.is_dir()),
    reason="Phase 1/2 baseline outputs required",
)
def test_opportunity_validation_and_pipeline_reproducibility(tmp_path: Path) -> None:
    """Opportunity validator rejects overlapping alias/suggestion opp and pipeline is deterministic."""
    context, analysis_report = build_repository_context(ANALYSIS_DIR)
    assert context.base_commit_hash == CLICK_BASE_COMMIT

    val_report = validate_opportunities(CLICK_BASELINE, analysis_report)
    assert val_report.total_evaluated == 6
    by_id = {r.opportunity_id: r for r in val_report.results}
    assert by_id["opp_command_suggestions_and_aliases"].is_valid is False
    assert by_id["opp_command_suggestions_and_aliases"].decision == "rejected"
    assert len(by_id["opp_command_suggestions_and_aliases"].existing_overlaps) >= 1
    assert val_report.accepted_count == 5
    assert val_report.rejected_count == 1

    pipeline = TaskGenerationPipeline()
    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"

    _, bundle1, quality1, files1 = pipeline.run(
        repo_path=CLICK_BASELINE,
        analysis_dir=ANALYSIS_DIR,
        output_dir=out1,
        provider_name="fixture",
    )
    _, bundle2, quality2, files2 = pipeline.run(
        repo_path=CLICK_BASELINE,
        analysis_dir=ANALYSIS_DIR,
        output_dir=out2,
        provider_name="fixture",
    )

    assert bundle1.task_count == 5
    assert all(t.base_commit == CLICK_BASE_COMMIT for t in bundle1.tasks)
    assert quality1.diversity_report.diversity_passed is True
    assert quality1.mean_overall_score > 7.0
    assert bundle1.model_dump() == bundle2.model_dump()
    assert quality1.model_dump() == quality2.model_dump()

    for key in (
        "opportunities_validated",
        "generated_tasks",
        "task_quality_report",
        "task_generation_report",
        "task_generation_prompt",
    ):
        assert files1[key].read_bytes() == files2[key].read_bytes()
