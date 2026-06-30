"""Tests unitaires — medical_data_utils (nettoyage, analyse, Alpaca)."""

from __future__ import annotations

import pytest

from medical_data_utils import (
    ANSWER_COL,
    PATIENT_COL,
    QUESTION_COL,
    alpaca_to_hf_row,
    analyze_row,
    clean_text,
    has_encoding_issues,
    is_generic_response,
    is_medical_relevant,
    is_truncated_response,
    load_rows_from_json,
    normalize_for_dedup,
    row_to_alpaca,
)


class TestCleanText:
    def test_strips_q_prefix(self):
        assert clean_text("Q. What is fever?") == "What is fever?"

    def test_normalizes_whitespace(self):
        assert clean_text("  hello   world  ") == "hello world"

    def test_none_returns_empty(self):
        assert clean_text(None) == ""


class TestEncodingAndTruncation:
    def test_replacement_char_detected(self):
        assert has_encoding_issues("bad\ufffdtext") is True

    def test_truncated_short_response(self):
        assert is_truncated_response("Too short", min_length=50) is True

    def test_truncated_ellipsis(self):
        assert is_truncated_response("A" * 60 + "...", min_length=50) is True

    def test_complete_sentence_not_truncated(self):
        text = "Take rest and consult your physician if symptoms persist."
        assert is_truncated_response(text, min_length=50) is False


class TestGenericResponse:
    def test_consult_doctor_online(self):
        assert is_generic_response("Please consult a doctor online for more help.") is True

    def test_detailed_medical_not_generic(self):
        long = "A" * 200
        assert is_generic_response(long) is False


class TestMedicalRelevance:
    def test_medical_keywords(self):
        assert is_medical_relevant("headache", "patient pain", "take aspirin") is True

    def test_non_medical(self):
        assert is_medical_relevant("weather today", "sunny", "nice day") is False


class TestAlpacaConversion:
    def test_row_to_alpaca(self):
        row = {
            QUESTION_COL: "Q. Fever?",
            PATIENT_COL: "I have high temperature for 2 days.",
            ANSWER_COL: "Monitor hydration and see a doctor if it persists.",
        }
        alpaca = row_to_alpaca(row)
        assert alpaca["instruction"] == "Fever?"
        assert "temperature" in alpaca["input"]
        assert alpaca["output"].startswith("Monitor")

    def test_alpaca_to_hf_roundtrip(self):
        alpaca = {"instruction": "Q?", "input": "ctx", "output": "ans."}
        hf = alpaca_to_hf_row(alpaca)
        assert hf[QUESTION_COL] == "Q?"
        assert hf[PATIENT_COL] == "ctx"
        assert hf[ANSWER_COL] == "ans."


class TestAnalyzeRow:
    def test_flags_short_doctor(self):
        row = {
            QUESTION_COL: "What is diabetes?",
            PATIENT_COL: "I have thirst and frequent urination for weeks.",
            ANSWER_COL: "See doctor.",
        }
        flags = analyze_row(row, min_doctor_len=50)
        assert flags["short_doctor"] is True

    def test_valid_row_minimal_flags(self):
        row = {
            QUESTION_COL: "What are symptoms of diabetes?",
            PATIENT_COL: "I have thirst and frequent urination with fatigue for weeks.",
            ANSWER_COL: (
                "Diabetes symptoms include increased thirst and urination. "
                "Consult your physician for blood glucose testing and treatment options."
            ),
        }
        flags = analyze_row(row)
        assert flags["truncated_doctor"] is False
        assert flags["non_medical"] is False


class TestLoadRowsFromJson:
    def test_rejects_non_list(self, tmp_path):
        p = tmp_path / "bad.json"
        p.write_text('{"not": "a list"}', encoding="utf-8")
        with pytest.raises(ValueError, match="liste"):
            load_rows_from_json(p)

    def test_loads_list(self, tmp_path):
        p = tmp_path / "ok.json"
        p.write_text('[{"instruction": "a"}]', encoding="utf-8")
        rows = load_rows_from_json(p)
        assert len(rows) == 1


class TestNormalizeForDedup:
    def test_case_insensitive(self):
        assert normalize_for_dedup("Hello") == normalize_for_dedup("hello")
