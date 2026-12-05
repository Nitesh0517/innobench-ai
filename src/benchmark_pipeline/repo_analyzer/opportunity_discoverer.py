"""Feature Opportunity Discovery: derives grounded candidate feature areas from AST & tests."""

from __future__ import annotations

from benchmark_pipeline.repo_analyzer.models import FeatureCategory
from benchmark_pipeline.repo_analyzer.models import FeatureOpportunity
from benchmark_pipeline.repo_analyzer.models import ModuleAnalysis
from benchmark_pipeline.repo_analyzer.models import ModuleRelationships
from benchmark_pipeline.repo_analyzer.models import TestInventory


def _find_class(
    modules_by_name: dict[str, ModuleAnalysis],
    class_name: str,
) -> tuple[ModuleAnalysis, list[str]] | None:
    """Locate a non-init module defining class_name and return (module, method_names)."""
    for mod_name in sorted(modules_by_name):
        mod = modules_by_name[mod_name]
        if mod.path.endswith("/__init__.py"):
            continue
        for cls in mod.classes:
            if cls.name == class_name:
                unique_methods = list(dict.fromkeys(m.name for m in cls.methods))
                return mod, unique_methods
    return None


def _tests_for_modules(
    module_names: list[str],
    test_inventory: TestInventory,
) -> list[str]:
    """Collect sorted unique test files associated with a list of source modules."""
    tests: set[str] = set()
    for mod in module_names:
        tests.update(test_inventory.source_to_test_map.get(mod, []))
    return sorted(tests)


def discover_feature_opportunities(
    modules: list[ModuleAnalysis],
    relationships: ModuleRelationships,
    features: list[FeatureCategory],
    test_inventory: TestInventory,
) -> list[FeatureOpportunity]:
    """Discover candidate new feature areas grounded in observed modules, classes, and tests."""
    modules_by_name = {m.module_name: m for m in modules}
    opportunities: list[FeatureOpportunity] = []
    seen_ids: set[str] = set()

    def add_opportunity(opp: FeatureOpportunity) -> None:
        if opp.opportunity_id not in seen_ids:
            seen_ids.add(opp.opportunity_id)
            opportunities.append(opp)

    # 1. Inspect extensible type-conversion hierarchy (e.g., ParamType)
    param_type_match = _find_class(modules_by_name, "ParamType")
    if param_type_match is not None:
        mod, methods = param_type_match
        subclasses = relationships.extension_base_classes.get("ParamType", [])
        rel_mods = sorted({mod.module_name, *(s.rsplit(".", 1)[0] for s in subclasses if "." in s)})
        add_opportunity(
            FeatureOpportunity(
                opportunity_id="opp_structured_param_types",
                feature_name="Structured & Composite Parameter Types (e.g., Key-Value / JSON / Range)",
                relevant_source_modules=rel_mods,
                existing_functionality=(
                    f"{mod.module_name}.ParamType exposes methods ({', '.join(methods[:6])}) "
                    f"and currently has {len(subclasses)} discovered internal subclasses."
                ),
                proposed_new_behavior=(
                    "Introduce built-in composite or structured parameter types (such as validated "
                    "key=value mapping pairs, JSON payload parsing, or bounded numeric/date ranges) "
                    "with shell-completion and error-reporting integration."
                ),
                technical_feasibility=(
                    "High: ParamType already defines a clean convert(value, param, ctx) contract "
                    "and shell_complete(ctx, param, incomplete) hook."
                ),
                potential_regression_risks=[
                    "Breaking repr/get_metavar/to_info_dict expectations in Parameter introspection",
                    "Inconsistent type-error messages across Option vs Argument contexts",
                    "Edge cases with multiple=True, nargs, or default value conversion",
                ],
                related_test_files=_tests_for_modules(rel_mods, test_inventory),
            )
        )

    # 2. Inspect help formatting & CLI introspection surface (e.g., HelpFormatter)
    formatter_match = _find_class(modules_by_name, "HelpFormatter")
    if formatter_match is not None:
        mod, methods = formatter_match
        core_mods = [m for m in (mod.module_name, "click.core") if m in modules_by_name]
        write_methods = [m for m in methods if m.startswith("write_") or m == "section"][:6]
        add_opportunity(
            FeatureOpportunity(
                opportunity_id="opp_structured_help_and_schema",
                feature_name="Structured Help / CLI Schema Export & Custom Section Rendering",
                relevant_source_modules=core_mods,
                existing_functionality=(
                    f"{mod.module_name}.HelpFormatter implements text-oriented help rendering "
                    f"({', '.join(write_methods)}), "
                    "while Command/Group expose to_info_dict() metadata."
                ),
                proposed_new_behavior=(
                    "Add declarative option grouping, deprecation/experimental badges in help output, "
                    "or deterministic machine-readable CLI schema export (JSON/Markdown) driven by "
                    "Command/Parameter metadata."
                ),
                technical_feasibility=(
                    "High: formatting logic is centralized in HelpFormatter and Command.format_help, "
                    "with existing info-dict metadata already tested."
                ),
                potential_regression_risks=[
                    "Altering default plain-text help alignment, wrapping, or ANSI styling snapshots",
                    "Breaking custom HelpFormatter subclasses overriding write_dl or write_usage",
                    "Changes to Command.to_info_dict() breaking downstream documentation generators",
                ],
                related_test_files=_tests_for_modules(core_mods, test_inventory),
            )
        )

    # 3. Inspect parameter validation / parser constraints (e.g., _OptionParser / OptionParser / Parameter)
    parser_match = (
        _find_class(modules_by_name, "OptionParser")
        or _find_class(modules_by_name, "_OptionParser")
        or _find_class(modules_by_name, "Parameter")
    )
    if parser_match is not None:
        mod, methods = parser_match
        rel_mods = sorted({m for m in (mod.module_name, "click.core", "click.exceptions") if m in modules_by_name})
        add_opportunity(
            FeatureOpportunity(
                opportunity_id="opp_declarative_param_constraints",
                feature_name="Declarative Parameter Constraints (Mutually Exclusive / Dependent Options)",
                relevant_source_modules=rel_mods,
                existing_functionality=(
                    f"{mod.module_name} handles option/argument tokenization and resolution "
                    f"(methods: {', '.join(methods[:6])}), but cross-parameter constraints require "
                    "ad-hoc user callbacks."
                ),
                proposed_new_behavior=(
                    "Support declarative cross-parameter rules (such as mutually_exclusive groups, "
                    "required_together, or requires=[...]) evaluated consistently during parsing "
                    "and reflected in usage/help output."
                ),
                technical_feasibility=(
                    "Medium-High: requires coordinated updates between Option/Parameter metadata, "
                    "OptionParser/Context validation, and UsageError reporting."
                ),
                potential_regression_risks=[
                    "Interaction bugs with default values, envvar fallback, and prompt=True",
                    "Resilient parsing mode (--help / shell completion) failing prematurely on constraints",
                    "Backward compatibility with custom Parameter subclasses",
                ],
                related_test_files=_tests_for_modules(rel_mods, test_inventory),
            )
        )

    # 4. Inspect command/group routing & error suggestion hooks (e.g., Group / UsageError)
    group_match = _find_class(modules_by_name, "Group")
    if group_match is not None:
        mod, methods = group_match
        rel_mods = sorted({m for m in (mod.module_name, "click.exceptions") if m in modules_by_name})
        add_opportunity(
            FeatureOpportunity(
                opportunity_id="opp_command_suggestions_and_aliases",
                feature_name="Command Aliases, Fuzzy Subcommand Suggestions & Prefix Dispatch",
                relevant_source_modules=rel_mods,
                existing_functionality=(
                    f"{mod.module_name}.Group resolves subcommands via resolve_command/get_command "
                    f"(total methods: {len(methods)}) and raises UsageError on unknown commands."
                ),
                proposed_new_behavior=(
                    "Provide native command aliases, optional unique-prefix resolution, or 'Did you mean ...?' "
                    "fuzzy suggestions for mistyped subcommands and option flags."
                ),
                technical_feasibility=(
                    "High: resolve_command() and NoSuchOption formatting are localized extension points "
                    "with Python stdlib difflib available (zero new dependencies)."
                ),
                potential_regression_risks=[
                    "Changing UsageError message text asserted by existing error-handling tests",
                    "Ambiguous alias collisions during lazy or dynamic Group.list_commands()",
                    "Unexpected command execution if prefix matching is enabled by default",
                ],
                related_test_files=_tests_for_modules(rel_mods, test_inventory),
            )
        )

    # 5. Inspect shell completion extension hierarchy (e.g., ShellComplete)
    comp_match = _find_class(modules_by_name, "ShellComplete")
    if comp_match is not None:
        mod, methods = comp_match
        subclasses = relationships.extension_base_classes.get("ShellComplete", [])
        subclass_names = [s.split(".")[-1] for s in subclasses]
        add_opportunity(
            FeatureOpportunity(
                opportunity_id="opp_shell_completion_targets",
                feature_name="Additional Shell Completion Backends & Dynamic Completion Filtering",
                relevant_source_modules=[mod.module_name],
                existing_functionality=(
                    f"{mod.module_name}.ShellComplete defines completion script generation "
                    f"({', '.join(methods[:5])}) with {len(subclasses)} registered subclasses "
                    f"({', '.join(subclass_names)})."
                ),
                proposed_new_behavior=(
                    "Add support for an additional shell backend (such as Nushell or Elvish) "
                    "or structured completion metadata filtering/caching across nested Groups."
                ),
                technical_feasibility=(
                    "High: ShellComplete and add_completion_class() provide a registry-based plugin pattern."
                ),
                potential_regression_risks=[
                    "Breaking _complete_internal environment variable protocol across existing shells",
                    "Escaping or quoting bugs in generated shell template scripts",
                    "Regressions in CompletionItem serialization",
                ],
                related_test_files=_tests_for_modules([mod.module_name], test_inventory),
            )
        )

    # 6. Inspect test runner & harness capabilities (e.g., CliRunner)
    runner_match = _find_class(modules_by_name, "CliRunner")
    if runner_match is not None:
        mod, methods = runner_match
        add_opportunity(
            FeatureOpportunity(
                opportunity_id="opp_cli_runner_diagnostics",
                feature_name="Enhanced CliRunner Result Diagnostics & Invocation Sandboxing",
                relevant_source_modules=[mod.module_name],
                existing_functionality=(
                    f"{mod.module_name}.CliRunner provides invoke() and isolated_filesystem() "
                    f"({', '.join(methods[:6])}) returning a Result object."
                ),
                proposed_new_behavior=(
                    "Extend CliRunner/Result with structured stream separation controls, execution "
                    "duration / exit-reason diagnostics, or pre-populated temporary fixture files "
                    "in isolated_filesystem()."
                ),
                technical_feasibility=(
                    "High: CliRunner and Result are self-contained in click.testing with comprehensive "
                    "dedicated tests."
                ),
                potential_regression_risks=[
                    "Altering stdout/stderr stream merging or BytesIO/TextIOWrapper encoding behavior",
                    "Broken working-directory restoration on exception inside isolated_filesystem()",
                    "Breaking existing Result attributes or __repr__",
                ],
                related_test_files=_tests_for_modules([mod.module_name], test_inventory),
            )
        )

    # 7. Generic fallback discovery for arbitrary Python repositories
    if len(opportunities) < 3:
        for base_name, children in sorted(relationships.extension_base_classes.items()):
            match = _find_class(modules_by_name, base_name)
            if match is None:
                continue
            mod, _ = match
            opp_id = f"opp_extend_{base_name.lower()}"
            add_opportunity(
                FeatureOpportunity(
                    opportunity_id=opp_id,
                    feature_name=f"New {base_name} Extension Variant & Lifecycle Hook",
                    relevant_source_modules=[mod.module_name],
                    existing_functionality=(
                        f"{mod.module_name}.{base_name} serves as a base class for "
                        f"{len(children)} subclass(es)."
                    ),
                    proposed_new_behavior=(
                        f"Implement a new specialized {base_name} subclass or configurable hook "
                        "following existing subclass contracts."
                    ),
                    technical_feasibility="Medium-High: leverages an established inheritance seam.",
                    potential_regression_risks=[
                        f"Breaking shared assumptions across existing {base_name} subclasses"
                    ],
                    related_test_files=_tests_for_modules([mod.module_name], test_inventory),
                )
            )
            if len(opportunities) >= 5:
                break

    if len(opportunities) < 3:
        # Use highest fan-in modules from feature categories as generic candidates.
        ranked_mods = sorted(
            features,
            key=lambda f: (-len(f.key_classes) - len(f.key_functions), f.category_id),
        )
        for feat in ranked_mods:
            add_opportunity(
                FeatureOpportunity(
                    opportunity_id=f"opp_enhance_{feat.category_id}",
                    feature_name=f"Capability Extension in {feat.name}",
                    relevant_source_modules=feat.source_modules,
                    existing_functionality=feat.summary,
                    proposed_new_behavior=(
                        f"Add an opt-in behavioral option or utility API within {', '.join(feat.source_modules)} "
                        "preserving backward compatibility."
                    ),
                    technical_feasibility="Medium: scoped to an existing modular capability group.",
                    potential_regression_risks=[
                        "Regressions in existing public API signatures or default behavior"
                    ],
                    related_test_files=feat.related_test_files,
                )
            )
            if len(opportunities) >= 5:
                break

    return opportunities
