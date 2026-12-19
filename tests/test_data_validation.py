#!/usr/bin/env python3
"""Unit tests for the lightweight structural validation tool (no fabricated dialect data)."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import validate_data  # noqa: E402


class RepositoryStructureTests(unittest.TestCase):
    """Validate the repository structure, separated data model, and error reporting."""

    def test_actual_repository_passes_structural_validation(self) -> None:
        result = validate_data.validate_repository(REPO_ROOT, check_links=True)
        self.assertTrue(result["ok"], msg=f"Validation errors: {result['errors']}")
        self.assertEqual(result["stats"]["schemas_checked"], 6)
        self.assertEqual(result["stats"]["datasets_checked"], 6)
        self.assertEqual(result["stats"]["test_json_checked"], 2)

    def test_validator_catches_invalid_verification_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["entries"].append(
                {
                    "id": "voc-9001",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "INVALID_STATUS",
                    "dialect_scope": "غير محددة",
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("verification_status" in err and "voc-9001" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_rejects_dialect_scope_value_in_verification_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["entries"].append(
                {
                    "id": "voc-9002",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "مشتركة مع لهجات أخرى",
                    "dialect_scope": "غير محددة",
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("verification_status" in err and "voc-9002" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_invalid_dialect_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["entries"].append(
                {
                    "id": "voc-9003",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "INVALID_SCOPE",
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("dialect_scope" in err and "voc-9003" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_missing_dialect_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["entries"].append(
                {
                    "id": "voc-9004",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "غير مؤكدة",
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("dialect_scope" in err and "voc-9004" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_rejects_unverified_online_claim_as_verified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["entries"].append(
                {
                    "id": "voc-9005",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "موثقة",
                    "dialect_scope": "غير محددة",
                    "source": {
                        "type": "unverified_online_claim",
                        "reference": None,
                    },
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("unverified_online_claim" in err and "voc-9005" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_invalid_source_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["entries"].append(
                {
                    "id": "voc-9006",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                    "source": {
                        "type": "INVALID_SOURCE_TYPE",
                    },
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("source.type" in err and "voc-9006" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_invalid_calendar_dates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["last_updated"] = "2026-02-30"
            data["entries"].append(
                {
                    "id": "voc-9007",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                    "date_recorded": "2026-13-01",
                    "source": {
                        "type": "community_submission",
                        "collection_date": "2026-04-31",
                    },
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(any("last_updated" in e for e in result["errors"]))
            self.assertTrue(any("date_recorded" in e and "voc-9007" in e for e in result["errors"]))
            self.assertTrue(any("collection_date" in e and "voc-9007" in e for e in result["errors"]))

    def test_validator_catches_global_duplicate_entry_id_across_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            vocab_data = json.loads(vocab_path.read_text(encoding="utf-8"))
            vocab_data["entries"].append(
                {
                    "id": "voc-9001",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                }
            )
            vocab_path.write_text(json.dumps(vocab_data, ensure_ascii=False), encoding="utf-8")

            verbs_path = root / "data" / "verbs.json"
            verbs_data = json.loads(verbs_path.read_text(encoding="utf-8"))
            verbs_data["entries"].append(
                {
                    "id": "voc-9001",
                    "verb": "PLACEHOLDER_VERB",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                }
            )
            verbs_path.write_text(json.dumps(verbs_data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("global duplicate id 'voc-9001'" in e for e in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_duplicate_source_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            for idx in (1, 2):
                data["entries"].append(
                    {
                        "id": f"voc-900{idx}",
                        "word": f"PLACEHOLDER_{idx}",
                        "meanings": ["PLACEHOLDER_MEANING"],
                        "verification_status": "غير مؤكدة",
                        "dialect_scope": "غير محددة",
                        "source": {
                            "source_id": "src-9001",
                            "type": "community_submission",
                        },
                    }
                )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("duplicate source_id 'src-9001'" in e and "voc-9002" in e for e in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_broken_related_and_nested_region_references(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            vocab_data = json.loads(vocab_path.read_text(encoding="utf-8"))
            vocab_data["entries"].append(
                {
                    "id": "voc-9001",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                    "example_sentences": [
                        {"sentence": "PLACEHOLDER_EX", "region_id": "reg-8881"}
                    ],
                }
            )
            vocab_path.write_text(json.dumps(vocab_data, ensure_ascii=False), encoding="utf-8")

            verbs_path = root / "data" / "verbs.json"
            verbs_data = json.loads(verbs_path.read_text(encoding="utf-8"))
            verbs_data["entries"].append(
                {
                    "id": "vrb-9001",
                    "verb": "PLACEHOLDER_VERB",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                    "conjugations": [
                        {"tense_or_mood": "PLACEHOLDER", "form": None, "region_id": "reg-8882"}
                    ],
                }
            )
            verbs_path.write_text(json.dumps(verbs_data, ensure_ascii=False), encoding="utf-8")

            ex_path = root / "data" / "examples.json"
            ex_data = json.loads(ex_path.read_text(encoding="utf-8"))
            ex_data["entries"].append(
                {
                    "id": "exm-9001",
                    "text": "PLACEHOLDER_TEXT",
                    "arabic_explanation": "PLACEHOLDER_EXPL",
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                    "region_ids": ["reg-8883"],
                    "related_entry_ids": ["voc-9999"],
                }
            )
            ex_path.write_text(json.dumps(ex_data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(any("reg-8881" in e and "example_sentences" in e for e in result["errors"]))
            self.assertTrue(any("reg-8882" in e and "conjugations" in e for e in result["errors"]))
            self.assertTrue(any("reg-8883" in e and "exm-9001" in e for e in result["errors"]))
            self.assertTrue(any("voc-9999" in e and "related_entry_id" in e for e in result["errors"]))

    def test_validator_enforces_regions_schema_without_dialect_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            reg_path = root / "data" / "regions.json"
            reg_data = json.loads(reg_path.read_text(encoding="utf-8"))
            reg_data["entries"].append(
                {
                    "id": "reg-9001",
                    "name_ar": "PLACEHOLDER_REGION",
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                }
            )
            reg_path.write_text(json.dumps(reg_data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("unexpected additional property 'dialect_scope'" in e for e in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_enforces_unique_and_max_items_on_allowed_statuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["allowed_verification_statuses"] = [
                "موثقة",
                "موثقة",
                "مؤكدة محلياً",
                "غير مؤكدة",
            ]
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(any("maxItems" in e for e in result["errors"]))
            self.assertTrue(any("uniqueItems" in e for e in result["errors"]))

    def test_validator_requires_evidence_reference_for_verified_community_submission(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["entries"].append(
                {
                    "id": "voc-9008",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "موثقة",
                    "dialect_scope": "غير محددة",
                    "source": {
                        "type": "community_submission",
                        "reference": "   ",
                    },
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("community_submission" in e and "source.reference" in e and "voc-9008" in e for e in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

            # Adding an explicit evidence reference allows structural validation to pass
            data["entries"][-1]["source"]["reference"] = "PLACEHOLDER_PUBLISHED_REF"
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            result_ok = validate_data.validate_repository(root, check_links=False)
            self.assertTrue(result_ok["ok"], msg=f"Unexpected errors: {result_ok['errors']}")

    def test_oral_testimony_without_publication_consent_is_structurally_valid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["entries"].append(
                {
                    "id": "voc-9009",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                    "source": {
                        "type": "direct_oral_testimony",
                        "consent_recorded": True,
                        "publication_consent_recorded": False,
                        "uncertainty_notes": "PLACEHOLDER_NO_PUBLICATION_CONSENT",
                    },
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertTrue(result["ok"], msg=f"Unexpected errors: {result['errors']}")

    @unittest.skipUnless(validate_data.HAS_PYYAML, "PyYAML not installed")
    def test_github_issue_templates_yaml_valid(self) -> None:
        result = validate_data.validate_repository(REPO_ROOT, check_links=False)
        self.assertEqual(result["stats"]["yaml_validation_status"], "checked")
        self.assertEqual(result["stats"]["yaml_templates_checked"], 3)
        self.assertTrue(result["ok"], msg=f"Validation errors: {result['errors']}")

    def test_validator_catches_invalid_calendar_dates_in_tests_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            sp_path = root / "tests" / "spelling-tests.json"
            sp_data = json.loads(sp_path.read_text(encoding="utf-8"))
            sp_data["last_updated"] = "2026-02-29"
            sp_path.write_text(json.dumps(sp_data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("spelling-tests.json.last_updated" in e for e in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_mismatched_allowed_dialect_scopes_header(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["allowed_dialect_scopes"] = ["غير محددة"]
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("allowed_dialect_scopes" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_duplicate_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            for _ in range(2):
                data["entries"].append(
                    {
                        "id": "voc-9001",
                        "word": "PLACEHOLDER_TOKEN",
                        "meanings": ["PLACEHOLDER_MEANING"],
                        "verification_status": "غير مؤكدة",
                        "dialect_scope": "غير محددة",
                    }
                )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("duplicate id" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_missing_required_field(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["entries"].append(
                {
                    "id": "voc-9001",
                    "word": "PLACEHOLDER_TOKEN",
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("missing required field 'meanings'" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_broken_region_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            vocab_path = root / "data" / "vocabulary.json"
            data = json.loads(vocab_path.read_text(encoding="utf-8"))
            data["entries"].append(
                {
                    "id": "voc-9001",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "region_ids": ["reg-9999"],
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                }
            )
            vocab_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("reg-9999" in err and "voc-9001" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_invalid_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            (root / "data" / "vocabulary.json").write_text("{ invalid json", encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("invalid JSON syntax" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_invalid_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            (root / "data" / "vocabulary.json").write_bytes(b"\xff\xfe\x00\x01")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("invalid UTF-8" in err or "NUL byte" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_catches_broken_markdown_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            (root / "README.md").write_text("[broken](does-not-exist.md)\n", encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=True)
            self.assertFalse(result["ok"])
            self.assertTrue(
                any("broken relative link" in err for err in result["errors"]),
                msg=f"Unexpected errors: {result['errors']}",
            )

    def test_validator_accepts_consistent_synthetic_cross_reference(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._copy_minimal_repo(Path(tmp))
            original_count = sum(len(json.loads((root / "data" / (name + ".json")).read_text(encoding="utf-8"))["entries"]) for name in ("vocabulary", "verbs", "expressions", "proverbs", "examples", "regions"))
            reg_path = root / "data" / "regions.json"
            reg_data = json.loads(reg_path.read_text(encoding="utf-8"))
            reg_data["entries"].append(
                {
                    "id": "reg-9001",
                    "name_ar": "PLACEHOLDER_REGION",
                    "verification_status": "غير مؤكدة",
                }
            )
            reg_path.write_text(json.dumps(reg_data, ensure_ascii=False), encoding="utf-8")

            vocab_path = root / "data" / "vocabulary.json"
            vocab_data = json.loads(vocab_path.read_text(encoding="utf-8"))
            vocab_data["entries"].append(
                {
                    "id": "voc-9001",
                    "word": "PLACEHOLDER_TOKEN",
                    "meanings": ["PLACEHOLDER_MEANING"],
                    "region_ids": ["reg-9001"],
                    "verification_status": "مؤكدة محلياً",
                    "dialect_scope": "مشتركة مع لهجات أخرى",
                }
            )
            vocab_path.write_text(json.dumps(vocab_data, ensure_ascii=False), encoding="utf-8")

            ex_path = root / "data" / "examples.json"
            ex_data = json.loads(ex_path.read_text(encoding="utf-8"))
            ex_data["entries"].append(
                {
                    "id": "exm-9001",
                    "text": "PLACEHOLDER_SENTENCE",
                    "arabic_explanation": "PLACEHOLDER_EXPLANATION",
                    "region_ids": ["reg-9001"],
                    "related_entry_ids": ["voc-9001"],
                    "verification_status": "غير مؤكدة",
                    "dialect_scope": "غير محددة",
                }
            )
            ex_path.write_text(json.dumps(ex_data, ensure_ascii=False), encoding="utf-8")

            result = validate_data.validate_repository(root, check_links=False)
            self.assertTrue(result["ok"], msg=f"Unexpected errors: {result['errors']}")
            self.assertEqual(result["stats"]["total_data_entries"], original_count + 3)

    @staticmethod
    def _copy_minimal_repo(dest: Path) -> Path:
        for folder in ("data", "schemas", "tests"):
            shutil.copytree(REPO_ROOT / folder, dest / folder)
        return dest


if __name__ == "__main__":
    unittest.main()
