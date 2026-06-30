"""
Utilitaires partagés — analyse et nettoyage du dataset médical expérimental.

Dataset source : ruslanmv/ai-medical-chatbot (Hugging Face)
AVERTISSEMENT : données non validées cliniquement — usage R&D uniquement.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any, Iterator

REPO_ROOT = Path(__file__).resolve().parents[2]
MEDICAL_DATASET_ROOT = REPO_ROOT / "medical_dataset"
DEFAULT_HF_NAME = "ruslanmv/ai-medical-chatbot"
DEFAULT_HF_SPLIT = "train"

QUESTION_COL = "Description"
PATIENT_COL = "Patient"
ANSWER_COL = "Doctor"

MEDICAL_KEYWORDS = re.compile(
    r"\b("
    r"pain|symptom|doctor|patient|treatment|medicine|medication|disease|disorder|"
    r"fever|cough|headache|infection|diagnosis|blood|skin|heart|diabetes|"
    r"cancer|thyroid|acne|allergy|hospital|medical|health|dose|tablet|surgery|"
    r"x-?ray|mri|ct\s*scan|prescription|clinical|therapy|vaccine|virus|bacteria|"
    r"pregnancy|anxiety|depression|injury|fracture|nausea|vomit|diarrhea|"
    r"hypertension|cholesterol|asthma|arthritis|ulcer|rash|swelling|"
    r"physician|nurse|pharmacy|antibiotic|analgesic|symptom"
    r")\b",
    re.IGNORECASE,
)

GENERIC_DOCTOR_PATTERNS = re.compile(
    r"(?:"
    r"consult\s+(?:a\s+)?(?:doctor|physician|specialist)\s+online|"
    r"for\s+further\s+information\s+consult|"
    r"please\s+consult\s+(?:a\s+)?(?:doctor|physician)|"
    r"write\s+back\s+(?:for|with)|"
    r"thank\s+you\s+for\s+(?:using|choosing|contacting)"
    r")",
    re.IGNORECASE,
)

INVALID_CHAR_PATTERN = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffd]")
REPLACEMENT_CHAR = "\ufffd"


def clean_text(text: str | None) -> str:
    """Normalise espaces et préfixe « Q. » fréquent dans Description."""
    if not text:
        return ""
    text = str(text).replace("\xa0", " ")
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\s+", " ", text.strip())
    return re.sub(r"^Q\.\s*", "", text, flags=re.IGNORECASE)


def normalize_for_dedup(text: str) -> str:
    return clean_text(text).lower()


def has_encoding_issues(text: str) -> bool:
    if REPLACEMENT_CHAR in text:
        return True
    return bool(INVALID_CHAR_PATTERN.search(text))


def is_truncated_response(text: str, min_length: int = 50) -> bool:
    """Détecte les réponses médecin probablement tronquées."""
    text = text.strip()
    if len(text) < min_length:
        return True
    if text.endswith("..."):
        return True
    if len(text) >= min_length and text[-1] not in ".!?\"')":
        return not bool(re.search(r"[.!?][\"')\]]*\s*$", text))
    return False


def is_generic_response(text: str, max_length: int = 150) -> bool:
    """Réponses trop courtes et génériques (renvoi vers consultation en ligne)."""
    text = text.strip()
    if len(text) > max_length:
        return False
    return bool(GENERIC_DOCTOR_PATTERNS.search(text))


def is_medical_relevant(description: str, patient: str, doctor: str) -> bool:
    combined = f"{description} {patient} {doctor}"
    return bool(MEDICAL_KEYWORDS.search(combined))


def row_to_alpaca(row: dict[str, Any]) -> dict[str, str]:
    """Convertit une ligne HF en format Alpaca (instruction / input / output)."""
    description = clean_text(row.get(QUESTION_COL, ""))
    patient = clean_text(row.get(PATIENT_COL, ""))
    doctor = clean_text(row.get(ANSWER_COL, ""))
    return {
        "instruction": description,
        "input": patient,
        "output": doctor,
    }


def analyze_row(
    row: dict[str, Any],
    *,
    min_description_len: int = 10,
    min_patient_len: int = 20,
    min_doctor_len: int = 50,
) -> dict[str, bool]:
    """Retourne les drapeaux de qualité pour une ligne."""
    description = row.get(QUESTION_COL) or ""
    patient = row.get(PATIENT_COL) or ""
    doctor = row.get(ANSWER_COL) or ""

    desc_clean = clean_text(description)
    patient_clean = clean_text(patient)
    doctor_clean = clean_text(doctor)

    return {
        "null_description": description is None,
        "null_patient": patient is None,
        "null_doctor": doctor is None,
        "empty_description": not desc_clean,
        "empty_patient": not patient_clean,
        "empty_doctor": not doctor_clean,
        "short_description": 0 < len(desc_clean) < min_description_len,
        "short_patient": 0 < len(patient_clean) < min_patient_len,
        "short_doctor": 0 < len(doctor_clean) < min_doctor_len,
        "encoding_issue": any(
            has_encoding_issues(t) for t in (description, patient, doctor)
        ),
        "truncated_doctor": bool(doctor_clean) and is_truncated_response(doctor_clean),
        "generic_doctor": bool(doctor_clean) and is_generic_response(doctor_clean),
        "non_medical": not is_medical_relevant(desc_clean, patient_clean, doctor_clean),
        "missing_doctor": not doctor_clean,
        "missing_patient_context": not patient_clean,
    }


def iter_hf_rows(
    hf_name: str = DEFAULT_HF_NAME,
    split: str = DEFAULT_HF_SPLIT,
    max_samples: int | None = None,
    seed: int = 42,
) -> Iterator[dict[str, Any]]:
    from datasets import load_dataset

    raw = load_dataset(hf_name, split=split)
    if max_samples and max_samples < len(raw):
        raw = raw.shuffle(seed=seed).select(range(max_samples))
    for row in raw:
        yield dict(row)


def load_rows_from_json(path: Path) -> list[dict[str, Any]]:
    import json

    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"JSON attendu : liste d'objets, reçu {type(data)}")
    return data


def alpaca_to_hf_row(example: dict[str, Any]) -> dict[str, str]:
    """Reconvertit Alpaca vers colonnes HF pour réutiliser analyze_row."""
    return {
        QUESTION_COL: example.get("instruction", ""),
        PATIENT_COL: example.get("input", ""),
        ANSWER_COL: example.get("output", ""),
    }
