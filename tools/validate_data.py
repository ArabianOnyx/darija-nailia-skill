#!/usr/bin/env python3
"""Lightweight structural validator for the Darija Nailia documentation repo.

Uses Python standard library only (no external dependencies).

Important distinction:
1. JSON Schema files in `schemas/` describe the project's data contract using
   Draft 2020-12 syntax.
2. This script implements selected, project-specific structural checks
   (UTF-8, JSON syntax, required fields, selected schema keywords, allowed
   `verification_status` and `dialect_scope` enums, unique IDs, cross-file
   references, and relative Markdown links).
3. Full standards-compliant JSON Schema validation is NOT installed or claimed
   here. Nor does this script perform linguistic verification.
"""

from __future__ import annotations

import datetime
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote

try:
    import yaml  # Optional: only used for YAML syntax checks if installed

    HAS_PYYAML = True
except ImportError:
    yaml = None  # type: ignore[assignment]
    HAS_PYYAML = False

ALLOWED_VERIFICATION_STATUSES = [
    "موثقة",
    "مؤكدة محلياً",
    "غير مؤكدة",
]

ALLOWED_DIALECT_SCOPES = [
    "نائلية موثقة",
    "مشتركة مع لهجات أخرى",
    "غير محددة",
]

ALLOWED_SOURCE_TYPES = [
    "direct_oral_testimony",
    "published_linguistic_research",
    "historical_written_source",
    "literary_or_poetic_source",
    "public_audio_or_video_recording",
    "community_submission",
    "unverified_online_claim",
]

DATASET_SCHEMA_MAP = {
    "vocabulary.json": "vocabulary.schema.json",
    "verbs.json": "verbs.schema.json",
    "expressions.json": "expressions.schema.json",
    "proverbs.json": "proverbs.schema.json",
    "examples.json": "examples.schema.json",
    "regions.json": "regions.schema.json",
}

LINGUISTIC_DATASETS = {
    "vocabulary.json",
    "verbs.json",
    "expressions.json",
    "proverbs.json",
    "examples.json",
}

TEXT_EXTENSIONS = {".json", ".md", ".yml", ".yaml", ".py"}
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
CODE_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)


def _check_calendar_date(value: Any, label: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        return f"{label}: date must be a string in YYYY-MM-DD format"
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return f"{label}: invalid date format {value!r}, expected YYYY-MM-DD"
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return f"{label}: invalid calendar date {value!r}"
    return None


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def _entry_label(data_name: str, idx: int, entry: Any) -> str:
    if isinstance(entry, dict) and isinstance(entry.get("id"), str) and entry["id"]:
        return f"data/{data_name} [id={entry['id']}, index={idx}]"
    return f"data/{data_name}.entries[{idx}]"


def validate_selected_schema_rules(
    value: Any, schema: dict[str, Any], path: str = "$"
) -> list[str]:
    """Check selected structural rules declared in the project's schema files.

    This is intentionally a lightweight custom subset check (not a full
    JSON Schema Draft 2020-12 engine).
    """
    errors: list[str] = []

    expected_type = schema.get("type")
    if expected_type is not None:
        allowed_types = expected_type if isinstance(expected_type, list) else [expected_type]
        if not any(_matches_type(value, t) for t in allowed_types):
            errors.append(
                f"{path}: invalid type {type(value).__name__}, expected {allowed_types}"
            )
            return errors

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value {value!r} not in allowed enum {schema['enum']}")

    if isinstance(value, str):
        min_length = schema.get("minLength")
        if min_length is not None and len(value) < min_length:
            errors.append(f"{path}: string length {len(value)} < minLength {min_length}")
        pattern = schema.get("pattern")
        if pattern is not None and re.search(pattern, value) is None:
            errors.append(f"{path}: string {value!r} does not match pattern {pattern!r}")

    if isinstance(value, list):
        min_items = schema.get("minItems")
        if min_items is not None and len(value) < min_items:
            errors.append(f"{path}: array length {len(value)} < minItems {min_items}")
        max_items = schema.get("maxItems")
        if max_items is not None and len(value) > max_items:
            errors.append(f"{path}: array length {len(value)} > maxItems {max_items}")
        if schema.get("uniqueItems") is True:
            seen_serialized: set[str] = set()
            for idx, item in enumerate(value):
                key = json.dumps(item, sort_keys=True, ensure_ascii=False)
                if key in seen_serialized:
                    errors.append(f"{path}[{idx}]: duplicate item violates uniqueItems")
                seen_serialized.add(key)
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(value):
                item_path = f"{path}[{idx}]"
                if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]:
                    item_path = f"{path}[{idx}, id={item['id']}]"
                errors.extend(validate_selected_schema_rules(item, item_schema, item_path))

    if isinstance(value, dict):
        required = schema.get("required", [])
        for key in required:
            if key not in value:
                errors.append(f"{path}: missing required field '{key}'")

        properties = schema.get("properties", {})
        additional_allowed = schema.get("additionalProperties", True)
        for key, prop_val in value.items():
            if key in properties:
                errors.extend(
                    validate_selected_schema_rules(prop_val, properties[key], f"{path}.{key}")
                )
            elif additional_allowed is False:
                errors.append(f"{path}: unexpected additional property '{key}'")

    return errors


def load_utf8_text(path: Path) -> tuple[str | None, str | None]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, f"{path}: unable to read file: {exc}"
    if b"\x00" in raw:
        return None, f"{path}: file contains NUL byte"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return None, f"{path}: invalid UTF-8 encoding: {exc}"
    return text, None


def load_json_file(path: Path) -> tuple[Any, str | None]:
    text, err = load_utf8_text(path)
    if err is not None:
        return None, err
    try:
        return json.loads(text), None
    except json.JSONDecodeError as exc:
        return None, f"{path}: invalid JSON syntax at line {exc.lineno}, col {exc.colno}: {exc.msg}"


def check_schema_structure(schema_path: Path, schema_data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(schema_data, dict):
        return [f"{schema_path}: schema root must be a JSON object"]
    for key in ("$schema", "title", "type", "properties", "required"):
        if key not in schema_data:
            errors.append(f"{schema_path}: schema missing required keyword '{key}'")

    is_linguistic = schema_path.name != "regions.schema.json"
    props = schema_data.get("properties", {})
    if isinstance(props, dict):
        if "allowed_verification_statuses" in props:
            item_enum = props["allowed_verification_statuses"].get("items", {}).get("enum")
            if item_enum != ALLOWED_VERIFICATION_STATUSES:
                errors.append(
                    f"{schema_path}: allowed_verification_statuses enum mismatch: {item_enum!r}"
                )
        else:
            errors.append(f"{schema_path}: missing property 'allowed_verification_statuses'")

        if is_linguistic:
            if "allowed_dialect_scopes" in props:
                ds_enum = props["allowed_dialect_scopes"].get("items", {}).get("enum")
                if ds_enum != ALLOWED_DIALECT_SCOPES:
                    errors.append(
                        f"{schema_path}: allowed_dialect_scopes enum mismatch: {ds_enum!r}"
                    )
            else:
                errors.append(f"{schema_path}: missing property 'allowed_dialect_scopes'")

        if "entries" in props:
            entry_schema = props["entries"].get("items", {})
            entry_props = entry_schema.get("properties", {})
            entry_required = entry_schema.get("required", [])
            vs_enum = entry_props.get("verification_status", {}).get("enum")
            if vs_enum != ALLOWED_VERIFICATION_STATUSES:
                errors.append(
                    f"{schema_path}: entry verification_status enum mismatch: {vs_enum!r}"
                )
            if is_linguistic:
                if "dialect_scope" not in entry_required:
                    errors.append(f"{schema_path}: entry missing required 'dialect_scope'")
                entry_ds_enum = entry_props.get("dialect_scope", {}).get("enum")
                if entry_ds_enum != ALLOWED_DIALECT_SCOPES:
                    errors.append(
                        f"{schema_path}: entry dialect_scope enum mismatch: {entry_ds_enum!r}"
                    )
            source_type_enum = (
                entry_props.get("source", {})
                .get("properties", {})
                .get("type", {})
                .get("enum")
            )
            if source_type_enum != ALLOWED_SOURCE_TYPES:
                errors.append(
                    f"{schema_path}: entry source.type enum mismatch: {source_type_enum!r}"
                )
    return errors


def check_markdown_links(repo_root: Path) -> list[str]:
    errors: list[str] = []
    for md_path in sorted(repo_root.rglob("*.md")):
        if ".git" in md_path.parts:
            continue
        text, err = load_utf8_text(md_path)
        if err is not None:
            errors.append(err)
            continue
        stripped = CODE_FENCE_RE.sub("", text)
        for match in MARKDOWN_LINK_RE.finditer(stripped):
            raw_target = match.group(1).strip()
            if not raw_target or raw_target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            target_path_str = unquote(raw_target.split("#", 1)[0])
            if not target_path_str:
                continue
            resolved = (md_path.parent / target_path_str).resolve()
            if not resolved.exists():
                rel_md = md_path.relative_to(repo_root)
                errors.append(f"{rel_md}: broken relative link '{raw_target}'")
    return errors


def validate_repository(repo_root: Path, check_links: bool = True) -> dict[str, Any]:
    errors: list[str] = []
    stats: dict[str, Any] = {
        "utf8_files_checked": 0,
        "schemas_checked": 0,
        "datasets_checked": 0,
        "test_json_checked": 0,
        "total_data_entries": 0,
        "entries_by_dataset": {},
        "markdown_links_checked": check_links,
        "yaml_validation_status": "not_run",
        "yaml_templates_checked": 0,
    }

    # 1. UTF-8 check for all text files
    for file_path in sorted(repo_root.rglob("*")):
        if not file_path.is_file() or ".git" in file_path.parts:
            continue
        if file_path.suffix.lower() in TEXT_EXTENSIONS:
            stats["utf8_files_checked"] += 1
            _, err = load_utf8_text(file_path)
            if err is not None:
                errors.append(err)

    schemas_dir = repo_root / "schemas"
    data_dir = repo_root / "data"
    tests_dir = repo_root / "tests"

    # 2. Load and check schema contracts
    loaded_schemas: dict[str, dict[str, Any]] = {}
    if not schemas_dir.is_dir():
        errors.append("Missing required directory: schemas/")
    else:
        for schema_path in sorted(schemas_dir.glob("*.json")):
            stats["schemas_checked"] += 1
            schema_data, err = load_json_file(schema_path)
            if err is not None:
                errors.append(err)
                continue
            errors.extend(check_schema_structure(schema_path.relative_to(repo_root), schema_data))
            loaded_schemas[schema_path.name] = schema_data

    # 3. Validate datasets against selected schema rules + consistency rules
    loaded_datasets: dict[str, dict[str, Any]] = {}
    global_ids: dict[str, str] = {}
    global_source_ids: dict[str, str] = {}

    if not data_dir.is_dir():
        errors.append("Missing required directory: data/")
    else:
        for data_name, schema_name in DATASET_SCHEMA_MAP.items():
            data_path = data_dir / data_name
            if not data_path.is_file():
                errors.append(f"Missing dataset file: data/{data_name}")
                continue
            stats["datasets_checked"] += 1
            data_obj, err = load_json_file(data_path)
            if err is not None:
                errors.append(err)
                continue
            if schema_name not in loaded_schemas:
                errors.append(f"Missing schema file for data/{data_name}: schemas/{schema_name}")
                continue

            errors.extend(
                validate_selected_schema_rules(
                    data_obj, loaded_schemas[schema_name], path=f"data/{data_name}"
                )
            )

            if isinstance(data_obj, dict):
                statuses = data_obj.get("allowed_verification_statuses")
                if statuses != ALLOWED_VERIFICATION_STATUSES:
                    errors.append(
                        f"data/{data_name}: allowed_verification_statuses must equal "
                        f"{ALLOWED_VERIFICATION_STATUSES!r}"
                    )

                is_linguistic = data_name in LINGUISTIC_DATASETS
                if is_linguistic:
                    scopes = data_obj.get("allowed_dialect_scopes")
                    if scopes != ALLOWED_DIALECT_SCOPES:
                        errors.append(
                            f"data/{data_name}: allowed_dialect_scopes must equal "
                            f"{ALLOWED_DIALECT_SCOPES!r}"
                        )

                date_err = _check_calendar_date(
                    data_obj.get("last_updated"), f"data/{data_name}.last_updated"
                )
                if date_err is not None:
                    errors.append(date_err)

                entries = data_obj.get("entries", [])
                if isinstance(entries, list):
                    stats["entries_by_dataset"][data_name] = len(entries)
                    stats["total_data_entries"] += len(entries)
                    local_ids: set[str] = set()
                    for idx, entry in enumerate(entries):
                        label = _entry_label(data_name, idx, entry)
                        if not isinstance(entry, dict):
                            continue
                        entry_id = entry.get("id")
                        if isinstance(entry_id, str):
                            if entry_id in local_ids:
                                errors.append(f"{label}: duplicate id '{entry_id}' in file")
                            local_ids.add(entry_id)
                            if entry_id in global_ids:
                                errors.append(
                                    f"{label}: global duplicate id '{entry_id}' "
                                    f"(already defined in {global_ids[entry_id]})"
                                )
                            else:
                                global_ids[entry_id] = f"data/{data_name}"

                        vs = entry.get("verification_status")
                        if vs not in ALLOWED_VERIFICATION_STATUSES:
                            errors.append(
                                f"{label}: invalid verification_status {vs!r} "
                                f"(allowed: {ALLOWED_VERIFICATION_STATUSES!r})"
                            )

                        if is_linguistic:
                            ds = entry.get("dialect_scope")
                            if ds not in ALLOWED_DIALECT_SCOPES:
                                errors.append(
                                    f"{label}: invalid or missing dialect_scope {ds!r} "
                                    f"(allowed: {ALLOWED_DIALECT_SCOPES!r})"
                                )

                        rec_date_err = _check_calendar_date(
                            entry.get("date_recorded"), f"{label}.date_recorded"
                        )
                        if rec_date_err is not None:
                            errors.append(rec_date_err)

                        source = entry.get("source")
                        if isinstance(source, dict):
                            col_date_err = _check_calendar_date(
                                source.get("collection_date"), f"{label}.source.collection_date"
                            )
                            if col_date_err is not None:
                                errors.append(col_date_err)

                            src_id = source.get("source_id")
                            if isinstance(src_id, str) and src_id:
                                if src_id in global_source_ids:
                                    errors.append(
                                        f"{label}: duplicate source_id '{src_id}' "
                                        f"(already defined in {global_source_ids[src_id]})"
                                    )
                                else:
                                    global_source_ids[src_id] = label

                            src_type = source.get("type")
                            if src_type not in ALLOWED_SOURCE_TYPES:
                                errors.append(
                                    f"{label}: invalid source.type {src_type!r} "
                                    f"(allowed: {ALLOWED_SOURCE_TYPES!r})"
                                )
                            elif (
                                src_type == "unverified_online_claim"
                                and vs in ("موثقة", "مؤكدة محلياً")
                            ):
                                errors.append(
                                    f"{label}: source.type 'unverified_online_claim' cannot have "
                                    f"verification_status {vs!r} (must remain 'غير مؤكدة')"
                                )
                            elif src_type == "community_submission" and vs == "موثقة":
                                ref = source.get("reference")
                                if not isinstance(ref, str) or not ref.strip():
                                    errors.append(
                                        f"{label}: source.type 'community_submission' with "
                                        f"verification_status 'موثقة' requires a non-empty source.reference"
                                    )
                            # Note: for 'direct_oral_testimony', lack of publication consent
                            # ('publication_consent_recorded' False/None) does NOT invalidate the
                            # testimony itself; it restricts publishing identifiable recordings.
                loaded_datasets[data_name] = data_obj

        for extra_json in sorted(data_dir.glob("*.json")):
            if extra_json.name not in DATASET_SCHEMA_MAP:
                _, err = load_json_file(extra_json)
                if err is not None:
                    errors.append(err)

    # 4. Cross-file referential consistency
    region_ids: set[str] = set()
    if "regions.json" in loaded_datasets:
        for entry in loaded_datasets["regions.json"].get("entries", []):
            if isinstance(entry, dict) and isinstance(entry.get("id"), str):
                region_ids.add(entry["id"])

    lexical_ids: set[str] = set()
    for lex_name in ("vocabulary.json", "verbs.json", "expressions.json", "proverbs.json"):
        if lex_name in loaded_datasets:
            for entry in loaded_datasets[lex_name].get("entries", []):
                if isinstance(entry, dict) and isinstance(entry.get("id"), str):
                    lexical_ids.add(entry["id"])

    for data_name, data_obj in loaded_datasets.items():
        for idx, entry in enumerate(data_obj.get("entries", [])):
            if not isinstance(entry, dict):
                continue
            label = _entry_label(data_name, idx, entry)
            for ref_rid in entry.get("region_ids", []) or []:
                if ref_rid not in region_ids:
                    errors.append(
                        f"{label}: region_id '{ref_rid}' not found in data/regions.json"
                    )
            for ex_idx, ex_obj in enumerate(entry.get("example_sentences", []) or []):
                if isinstance(ex_obj, dict):
                    ex_rid = ex_obj.get("region_id")
                    if ex_rid is not None and ex_rid not in region_ids:
                        errors.append(
                            f"{label} example_sentences[{ex_idx}]: "
                            f"region_id '{ex_rid}' not found in data/regions.json"
                        )
            for c_idx, c_obj in enumerate(entry.get("conjugations", []) or []):
                if isinstance(c_obj, dict):
                    c_rid = c_obj.get("region_id")
                    if c_rid is not None and c_rid not in region_ids:
                        errors.append(
                            f"{label} conjugations[{c_idx}]: "
                            f"region_id '{c_rid}' not found in data/regions.json"
                        )
            if data_name == "examples.json":
                for rel_id in entry.get("related_entry_ids", []) or []:
                    if rel_id not in lexical_ids:
                        errors.append(
                            f"{label}: related_entry_id '{rel_id}' not found in lexical datasets"
                        )

    # 5. Validate tests/*.json syntax & basic envelope
    if tests_dir.is_dir():
        for test_json in sorted(tests_dir.glob("*.json")):
            stats["test_json_checked"] += 1
            test_obj, err = load_json_file(test_json)
            if err is not None:
                errors.append(err)
                continue
            if not isinstance(test_obj, dict):
                errors.append(f"tests/{test_json.name}: root must be a JSON object")
                continue
            for key in ("schema_version", "test_suite", "status", "cases"):
                if key not in test_obj:
                    errors.append(f"tests/{test_json.name}: missing required key '{key}'")
            t_date_err = _check_calendar_date(
                test_obj.get("last_updated"), f"tests/{test_json.name}.last_updated"
            )
            if t_date_err is not None:
                errors.append(t_date_err)
            cases = test_obj.get("cases", [])
            if not isinstance(cases, list):
                errors.append(f"tests/{test_json.name}: 'cases' must be an array")
            else:
                seen_case_ids: set[str] = set()
                for c_idx, case in enumerate(cases):
                    if not isinstance(case, dict):
                        errors.append(f"tests/{test_json.name}.cases[{c_idx}]: case must be an object")
                        continue
                    cid = case.get("id")
                    case_label = (
                        f"tests/{test_json.name} [id={cid}, index={c_idx}]"
                        if isinstance(cid, str) and cid
                        else f"tests/{test_json.name}.cases[{c_idx}]"
                    )
                    if not isinstance(cid, str) or not cid:
                        errors.append(f"{case_label}: missing string 'id'")
                    elif cid in seen_case_ids:
                        errors.append(f"{case_label}: duplicate case id '{cid}'")
                    else:
                        seen_case_ids.add(cid)
                    vs = case.get("verification_status")
                    if vs is not None and vs not in ALLOWED_VERIFICATION_STATUSES:
                        errors.append(
                            f"{case_label}: invalid verification_status {vs!r}"
                        )
                    ds = case.get("dialect_scope")
                    if ds is not None and ds not in ALLOWED_DIALECT_SCOPES:
                        errors.append(
                            f"{case_label}: invalid dialect_scope {ds!r}"
                        )

    # 6. Optional YAML syntax check for GitHub issue templates (no required dependency)
    issue_templates_dir = repo_root / ".github" / "ISSUE_TEMPLATE"
    if issue_templates_dir.is_dir():
        yaml_files = sorted(issue_templates_dir.glob("*.yml")) + sorted(
            issue_templates_dir.glob("*.yaml")
        )
        if HAS_PYYAML and yaml is not None:
            stats["yaml_validation_status"] = "checked"
            for yf in yaml_files:
                stats["yaml_templates_checked"] += 1
                text, err = load_utf8_text(yf)
                if err is not None:
                    errors.append(err)
                    continue
                try:
                    parsed = yaml.safe_load(text)
                except yaml.YAMLError as exc:
                    errors.append(f"{yf.relative_to(repo_root)}: invalid YAML syntax: {exc}")
                    continue
                if not isinstance(parsed, dict) or "name" not in parsed or "body" not in parsed:
                    errors.append(
                        f"{yf.relative_to(repo_root)}: GitHub issue template must be a mapping "
                        "containing 'name' and 'body'"
                    )
        else:
            stats["yaml_validation_status"] = "skipped_pyyaml_not_installed"

    # 7. Check relative Markdown links
    if check_links:
        errors.extend(check_markdown_links(repo_root))

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "stats": stats,
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    args = argv if argv is not None else sys.argv[1:]
    check_links = "--no-links" not in args
    repo_root = Path(__file__).resolve().parent.parent

    result = validate_repository(repo_root, check_links=check_links)
    stats = result["stats"]

    print("=== Darija Nailia Lightweight Structural Validation ===")
    print(
        "Scope: selected project-specific structural checks only "
        "(NOT full JSON Schema Draft 2020-12 compliance; NOT linguistic verification)."
    )
    print(f"UTF-8 files checked: {stats['utf8_files_checked']}")
    print(f"Schema contracts checked: {stats['schemas_checked']}")
    print(f"Dataset files checked: {stats['datasets_checked']}")
    print(f"Test JSON files checked: {stats['test_json_checked']}")
    print(f"Total data entries: {stats['total_data_entries']}")
    print(f"Markdown link check enabled: {stats['markdown_links_checked']}")
    print(
        f"YAML template check: {stats['yaml_validation_status']} "
        f"(checked: {stats['yaml_templates_checked']})"
    )

    if stats["total_data_entries"] == 0:
        print(
            "NOTE: Linguistic verification is NOT APPLICABLE yet because all datasets "
            "are intentionally empty templates."
        )

    if result["ok"]:
        print("RESULT: PASS (lightweight structural checks only)")
        return 0

    print(f"RESULT: FAIL ({len(result['errors'])} error(s) found)")
    for err in result["errors"]:
        print(f"  - {err}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
