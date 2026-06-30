"""Tests unitaires — pipeline nettoyage / validation dataset médical."""

from __future__ import annotations

from medical_data_utils import QUESTION_COL, PATIENT_COL, ANSWER_COL

# Import depuis scripts (sys.path configuré dans conftest)
from clean_medical_dataset import clean_dataset, should_keep_row
from validate_medical_dataset import validate_rows


def _valid_hf_row() -> dict:
    return {
        QUESTION_COL: "What are common symptoms of diabetes?",
        PATIENT_COL: "I have increased thirst and frequent urination for several weeks now.",
        ANSWER_COL: (
            "Common symptoms of diabetes include increased thirst, frequent urination, "
            "and fatigue. Blood glucose testing and consultation with a physician are recommended."
        ),
    }


class TestShouldKeepRow:
    def test_keeps_valid_row(self):
        keep, reason = should_keep_row(
            _valid_hf_row(),
            min_description_len=10,
            min_patient_len=20,
            min_doctor_len=50,
            drop_truncated=True,
            drop_generic=True,
            drop_non_medical=True,
            drop_encoding_issues=True,
        )
        assert keep is True
        assert reason is None

    def test_rejects_generic_doctor(self):
        row = _valid_hf_row()
        row[ANSWER_COL] = "Please consult a doctor online for further information."
        keep, reason = should_keep_row(
            row,
            min_description_len=10,
            min_patient_len=20,
            min_doctor_len=10,
            drop_truncated=False,
            drop_generic=True,
            drop_non_medical=False,
            drop_encoding_issues=False,
        )
        assert keep is False
        assert reason == "generic_doctor"


class TestCleanDataset:
    def test_dedup_triplet(self):
        row = _valid_hf_row()
        rows = [row, dict(row)]
        cleaned, removed = clean_dataset(
            rows,
            min_description_len=10,
            min_patient_len=20,
            min_doctor_len=50,
            drop_truncated=True,
            drop_generic=True,
            drop_non_medical=True,
            drop_encoding_issues=True,
            dedup_strategy="triplet",
        )
        assert len(cleaned) == 1
        assert removed.get("duplicate", 0) == 1

    def test_exports_alpaca_format(self):
        cleaned, _ = clean_dataset(
            [_valid_hf_row()],
            min_description_len=10,
            min_patient_len=20,
            min_doctor_len=50,
            drop_truncated=True,
            drop_generic=True,
            drop_non_medical=True,
            drop_encoding_issues=True,
            dedup_strategy="none",
        )
        assert "instruction" in cleaned[0]
        assert "input" in cleaned[0]
        assert "output" in cleaned[0]


class TestValidateRows:
    def test_counts_duplicates(self):
        row = _valid_hf_row()
        stats = validate_rows(
            [row, dict(row)],
            min_description_len=10,
            min_patient_len=20,
            min_doctor_len=50,
        )
        assert stats["total"] == 2
        assert stats["exact_duplicate_triplets"] == 1
        assert "flag_counts" in stats
        assert "length_stats" in stats
