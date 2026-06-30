#!/usr/bin/env python3
"""
Pipeline de nettoyage du dataset médical expérimental.

Charge ruslanmv/ai-medical-chatbot (ou JSON local), applique des filtres,
déduplique et exporte au format Alpaca pour le fine-tuning QLoRA.

AVERTISSEMENT : EXPÉRIMENTAL — non destiné à la production clinique.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from medical_data_utils import (
    ANSWER_COL,
    DEFAULT_HF_NAME,
    DEFAULT_HF_SPLIT,
    MEDICAL_DATASET_ROOT,
    PATIENT_COL,
    QUESTION_COL,
    analyze_row,
    clean_text,
    iter_hf_rows,
    load_rows_from_json,
    normalize_for_dedup,
    row_to_alpaca,
    alpaca_to_hf_row,
)

DEFAULT_OUTPUT = MEDICAL_DATASET_ROOT / "processed" / "medical_dataset_clean.json"
DEFAULT_SAMPLE_OUTPUT = (
    MEDICAL_DATASET_ROOT / "processed" / "medical_dataset_clean_sample.json"
)


def should_keep_row(
    row: dict[str, Any],
    *,
    min_description_len: int,
    min_patient_len: int,
    min_doctor_len: int,
    drop_truncated: bool,
    drop_generic: bool,
    drop_non_medical: bool,
    drop_encoding_issues: bool,
) -> tuple[bool, str | None]:
    flags = analyze_row(
        row,
        min_description_len=min_description_len,
        min_patient_len=min_patient_len,
        min_doctor_len=min_doctor_len,
    )

    if flags["empty_description"] or flags["empty_doctor"]:
        return False, "empty_field"
    if flags["short_description"] or flags["short_patient"] or flags["short_doctor"]:
        return False, "too_short"
    if drop_encoding_issues and flags["encoding_issue"]:
        return False, "encoding_issue"
    if drop_truncated and flags["truncated_doctor"]:
        return False, "truncated_doctor"
    if drop_generic and flags["generic_doctor"]:
        return False, "generic_doctor"
    if drop_non_medical and flags["non_medical"]:
        return False, "non_medical"
    return True, None


def clean_dataset(
    rows: list[dict[str, Any]],
    *,
    min_description_len: int,
    min_patient_len: int,
    min_doctor_len: int,
    drop_truncated: bool,
    drop_generic: bool,
    drop_non_medical: bool,
    drop_encoding_issues: bool,
    dedup_strategy: str,
) -> tuple[list[dict[str, str]], dict[str, int]]:
    removed: dict[str, int] = {}
    seen: set[tuple[str, ...]] = set()
    cleaned: list[dict[str, str]] = []

    for raw_row in rows:
        hf_row = (
            raw_row
            if QUESTION_COL in raw_row
            else alpaca_to_hf_row(raw_row)
        )
        keep, reason = should_keep_row(
            hf_row,
            min_description_len=min_description_len,
            min_patient_len=min_patient_len,
            min_doctor_len=min_doctor_len,
            drop_truncated=drop_truncated,
            drop_generic=drop_generic,
            drop_non_medical=drop_non_medical,
            drop_encoding_issues=drop_encoding_issues,
        )
        if not keep:
            removed[reason or "filtered"] = removed.get(reason or "filtered", 0) + 1
            continue

        alpaca = row_to_alpaca(hf_row)
        if dedup_strategy == "triplet":
            key = (
                normalize_for_dedup(alpaca["instruction"]),
                normalize_for_dedup(alpaca["input"]),
                normalize_for_dedup(alpaca["output"]),
            )
        elif dedup_strategy == "pair":
            key = (
                normalize_for_dedup(alpaca["instruction"]),
                normalize_for_dedup(alpaca["output"]),
            )
        else:
            key = ()

        if key and key in seen:
            removed["duplicate"] = removed.get("duplicate", 0) + 1
            continue
        if key:
            seen.add(key)

        cleaned.append(alpaca)

    return cleaned, removed


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Nettoie et exporte le dataset médical au format Alpaca"
    )
    parser.add_argument(
        "--source",
        choices=["hf", "local"],
        default="hf",
    )
    parser.add_argument("--hf-name", default=DEFAULT_HF_NAME)
    parser.add_argument("--split", default=DEFAULT_HF_SPLIT)
    parser.add_argument("--input", type=Path, help="JSON local si --source local")
    parser.add_argument(
        "--max-samples",
        type=int,
        default=None,
        help="Limiter les lignes chargées (utile pour tests rapides)",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--sample-output",
        type=Path,
        default=DEFAULT_SAMPLE_OUTPUT,
        help="Sous-ensemble pour le dépôt (défaut: 5000 lignes)",
    )
    parser.add_argument("--sample-size", type=int, default=5000)
    parser.add_argument("--min-description-len", type=int, default=10)
    parser.add_argument("--min-patient-len", type=int, default=20)
    parser.add_argument("--min-doctor-len", type=int, default=50)
    parser.add_argument(
        "--keep-truncated",
        action="store_true",
        help="Conserver les réponses médecin tronquées",
    )
    parser.add_argument(
        "--keep-generic",
        action="store_true",
        help="Conserver les réponses génériques",
    )
    parser.add_argument(
        "--keep-non-medical",
        action="store_true",
        help="Conserver les entrées sans mots-clés médicaux",
    )
    parser.add_argument(
        "--keep-encoding-issues",
        action="store_true",
        help="Conserver les lignes avec problèmes d'encodage",
    )
    parser.add_argument(
        "--dedup",
        choices=["triplet", "pair", "none"],
        default="triplet",
        help="Stratégie de déduplication",
    )
    parser.add_argument(
        "--no-sample",
        action="store_true",
        help="Ne pas écrire le fichier échantillon",
    )
    args = parser.parse_args()

    if args.source == "local":
        if not args.input:
            parser.error("--input requis avec --source local")
        rows = load_rows_from_json(args.input)
        if args.max_samples:
            rows = rows[: args.max_samples]
        source_label = str(args.input)
    else:
        print(f"Chargement HF : {args.hf_name} [{args.split}]")
        rows = list(
            iter_hf_rows(
                hf_name=args.hf_name,
                split=args.split,
                max_samples=args.max_samples,
            )
        )
        source_label = f"{args.hf_name} [{args.split}]"

    print(f"Lignes brutes : {len(rows):,} ({source_label})")

    cleaned, removed = clean_dataset(
        rows,
        min_description_len=args.min_description_len,
        min_patient_len=args.min_patient_len,
        min_doctor_len=args.min_doctor_len,
        drop_truncated=not args.keep_truncated,
        drop_generic=not args.keep_generic,
        drop_non_medical=not args.keep_non_medical,
        drop_encoding_issues=not args.keep_encoding_issues,
        dedup_strategy=args.dedup,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, ensure_ascii=False, indent=2)

    print(f"Export nettoyé : {args.output} ({len(cleaned):,} lignes)")
    print("Lignes supprimées :")
    for reason, count in sorted(removed.items(), key=lambda x: -x[1]):
        print(f"  - {reason}: {count:,}")

    if not args.no_sample and cleaned:
        sample = cleaned[: min(args.sample_size, len(cleaned))]
        args.sample_output.parent.mkdir(parents=True, exist_ok=True)
        with open(args.sample_output, "w", encoding="utf-8") as f:
            json.dump(sample, f, ensure_ascii=False, indent=2)
        print(f"Échantillon : {args.sample_output} ({len(sample):,} lignes)")

    retention = 100.0 * len(cleaned) / max(len(rows), 1)
    print(f"Taux de rétention : {retention:.1f}%")

    if not cleaned:
        print("Aucune ligne conservée — assouplir les filtres.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
