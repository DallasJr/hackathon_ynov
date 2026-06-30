#!/usr/bin/env python3
"""
Analyse la qualité du dataset médical expérimental (ruslanmv/ai-medical-chatbot).

Génère un rapport markdown avec statistiques et exemples de problèmes détectés.
AVERTISSEMENT : outil R&D — ne pas utiliser en production clinique.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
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

DEFAULT_REPORT = MEDICAL_DATASET_ROOT / "reports" / "validation_report.md"


def collect_issue_samples(
    issues: dict[str, list[dict[str, str]]],
    key: str,
    row: dict[str, Any],
    limit: int = 3,
) -> None:
    if len(issues[key]) >= limit:
        return
    alpaca = row_to_alpaca(row) if QUESTION_COL in row else row
    issues[key].append(
        {
            "instruction": alpaca.get("instruction", "")[:120],
            "input": alpaca.get("input", "")[:120],
            "output": alpaca.get("output", "")[:120],
        }
    )


def validate_rows(
    rows: list[dict[str, Any]],
    *,
    min_description_len: int,
    min_patient_len: int,
    min_doctor_len: int,
) -> dict[str, Any]:
    total = len(rows)
    flag_counts: Counter[str] = Counter()
    issue_samples: dict[str, list[dict[str, str]]] = {
        "truncated_doctor": [],
        "generic_doctor": [],
        "encoding_issue": [],
        "non_medical": [],
        "short_doctor": [],
        "duplicate": [],
    }

    exact_pairs: set[tuple[str, str]] = set()
    exact_triplets: set[tuple[str, str, str]] = set()
    dup_pair_count = 0
    dup_triplet_count = 0

    desc_lengths: list[int] = []
    patient_lengths: list[int] = []
    doctor_lengths: list[int] = []

    for raw_row in rows:
        row = (
            raw_row
            if QUESTION_COL in raw_row
            else alpaca_to_hf_row(raw_row)
        )
        flags = analyze_row(
            row,
            min_description_len=min_description_len,
            min_patient_len=min_patient_len,
            min_doctor_len=min_doctor_len,
        )
        for flag, active in flags.items():
            if active:
                flag_counts[flag] += 1
                if flag in issue_samples:
                    collect_issue_samples(issue_samples, flag, row)

        desc = clean_text(row.get(QUESTION_COL, ""))
        patient = clean_text(row.get(PATIENT_COL, ""))
        doctor = clean_text(row.get(ANSWER_COL, ""))

        desc_lengths.append(len(desc))
        patient_lengths.append(len(patient))
        doctor_lengths.append(len(doctor))

        pair = (normalize_for_dedup(desc), normalize_for_dedup(doctor))
        triplet = (
            normalize_for_dedup(desc),
            normalize_for_dedup(patient),
            normalize_for_dedup(doctor),
        )
        if pair in exact_pairs:
            dup_pair_count += 1
            collect_issue_samples(issue_samples, "duplicate", row)
        else:
            exact_pairs.add(pair)

        if triplet in exact_triplets:
            dup_triplet_count += 1
        else:
            exact_triplets.add(triplet)

    def percentile(values: list[int], p: float) -> int:
        if not values:
            return 0
        sorted_vals = sorted(values)
        idx = int(len(sorted_vals) * p / 100)
        idx = min(idx, len(sorted_vals) - 1)
        return sorted_vals[idx]

    return {
        "total": total,
        "flag_counts": dict(flag_counts),
        "exact_duplicate_pairs": dup_pair_count,
        "exact_duplicate_triplets": dup_triplet_count,
        "unique_desc_doctor_pairs": len(exact_pairs),
        "unique_full_triplets": len(exact_triplets),
        "length_stats": {
            "description": {
                "min": min(desc_lengths) if desc_lengths else 0,
                "median": percentile(desc_lengths, 50),
                "p95": percentile(desc_lengths, 95),
                "max": max(desc_lengths) if desc_lengths else 0,
            },
            "patient": {
                "min": min(patient_lengths) if patient_lengths else 0,
                "median": percentile(patient_lengths, 50),
                "p95": percentile(patient_lengths, 95),
                "max": max(patient_lengths) if patient_lengths else 0,
            },
            "doctor": {
                "min": min(doctor_lengths) if doctor_lengths else 0,
                "median": percentile(doctor_lengths, 50),
                "p95": percentile(doctor_lengths, 95),
                "max": max(doctor_lengths) if doctor_lengths else 0,
            },
        },
        "issue_samples": issue_samples,
    }


def render_markdown_report(
    stats: dict[str, Any],
    *,
    source: str,
    max_samples: int | None,
) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Rapport de qualité — dataset médical expérimental",
        "",
        "> **AVERTISSEMENT** : données **EXPÉRIMENTALES**, non destinées à la production clinique.",
        "",
        f"- **Source** : `{source}`",
        f"- **Échantillon analysé** : {stats['total']:,} lignes"
        + (f" (limite `--max-samples={max_samples}`)" if max_samples else " (dataset complet)"),
        f"- **Généré le** : {ts}",
        "",
        "## Résumé",
        "",
        f"| Métrique | Valeur |",
        f"|----------|--------|",
        f"| Total lignes | {stats['total']:,} |",
        f"| Paires Description+Doctor uniques | {stats['unique_desc_doctor_pairs']:,} |",
        f"| Triplets complets uniques | {stats['unique_full_triplets']:,} |",
        f"| Doublons exacts (Description+Doctor) | {stats['exact_duplicate_pairs']:,} |",
        f"| Doublons exacts (Description+Patient+Doctor) | {stats['exact_duplicate_triplets']:,} |",
        "",
        "## Problèmes détectés",
        "",
        "| Problème | Nombre | % |",
        "|----------|--------|---|",
    ]

    flag_labels = {
        "null_description": "Description nulle",
        "null_patient": "Patient nul",
        "null_doctor": "Doctor nul",
        "empty_description": "Description vide",
        "empty_patient": "Patient vide",
        "empty_doctor": "Doctor vide",
        "short_description": "Description trop courte",
        "short_patient": "Patient trop court",
        "short_doctor": "Doctor trop court",
        "encoding_issue": "Problème d'encodage",
        "truncated_doctor": "Réponse médecin tronquée",
        "generic_doctor": "Réponse générique / renvoi",
        "non_medical": "Contenu peu ou pas médical",
        "missing_doctor": "Réponse médecin manquante",
        "missing_patient_context": "Contexte patient manquant",
    }

    total = stats["total"] or 1
    for key, label in flag_labels.items():
        count = stats["flag_counts"].get(key, 0)
        pct = 100.0 * count / total
        lines.append(f"| {label} | {count:,} | {pct:.2f}% |")

    lines.extend(["", "## Statistiques de longueur (caractères)", ""])
    for col, col_stats in stats["length_stats"].items():
        lines.append(
            f"- **{col}** : min={col_stats['min']}, médiane={col_stats['median']}, "
            f"p95={col_stats['p95']}, max={col_stats['max']}"
        )

    lines.extend(["", "## Exemples de problèmes", ""])
    for issue_key, samples in stats["issue_samples"].items():
        if not samples:
            continue
        lines.append(f"### {issue_key}")
        lines.append("")
        for i, sample in enumerate(samples, 1):
            lines.append(f"**Exemple {i}**")
            lines.append(f"- instruction : {sample['instruction']!r}")
            lines.append(f"- input : {sample['input']!r}")
            lines.append(f"- output : {sample['output']!r}")
            lines.append("")

    lines.extend(
        [
            "## Recommandations de nettoyage",
            "",
            "1. Supprimer les doublons exacts (triplet Description+Patient+Doctor).",
            "2. Filtrer les réponses médecin tronquées (`truncated_doctor`).",
            "3. Retirer les réponses génériques de renvoi vers consultation en ligne.",
            "4. Exclure les entrées sans mots-clés médicaux évidents.",
            "5. Normaliser l'encodage (espaces insécables, caractères de remplacement).",
            "6. Exporter au format Alpaca pour `train_medical_model.py`.",
            "",
            "Pipeline : `python medical_dataset/scripts/clean_medical_dataset.py`",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyse qualité dataset médical expérimental (HF ou JSON local)"
    )
    parser.add_argument(
        "--source",
        choices=["hf", "local"],
        default="hf",
        help="Source des données (défaut: hf)",
    )
    parser.add_argument(
        "--hf-name",
        default=DEFAULT_HF_NAME,
        help="Dataset Hugging Face",
    )
    parser.add_argument(
        "--split",
        default=DEFAULT_HF_SPLIT,
        help="Split HF (défaut: train)",
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="Fichier JSON local (Alpaca ou HF brut)",
    )
    parser.add_argument(
        "--max-samples",
        type=int,
        default=None,
        help="Limiter le nombre de lignes analysées",
    )
    parser.add_argument(
        "--min-description-len",
        type=int,
        default=10,
    )
    parser.add_argument(
        "--min-patient-len",
        type=int,
        default=20,
    )
    parser.add_argument(
        "--min-doctor-len",
        type=int,
        default=50,
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_REPORT,
        help="Rapport markdown de sortie",
    )
    parser.add_argument(
        "--json-summary",
        type=Path,
        default=None,
        help="Export JSON des statistiques (optionnel)",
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
        rows = list(
            iter_hf_rows(
                hf_name=args.hf_name,
                split=args.split,
                max_samples=args.max_samples,
            )
        )
        source_label = f"{args.hf_name} [{args.split}]"

    print(f"Analyse de {len(rows):,} lignes depuis {source_label}...")
    stats = validate_rows(
        rows,
        min_description_len=args.min_description_len,
        min_patient_len=args.min_patient_len,
        min_doctor_len=args.min_doctor_len,
    )

    report = render_markdown_report(
        stats,
        source=source_label,
        max_samples=args.max_samples,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    print(f"Rapport écrit : {args.output}")

    if args.json_summary:
        export = {k: v for k, v in stats.items() if k != "issue_samples"}
        export["issue_sample_counts"] = {
            k: len(v) for k, v in stats["issue_samples"].items()
        }
        args.json_summary.parent.mkdir(parents=True, exist_ok=True)
        args.json_summary.write_text(
            json.dumps(export, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Résumé JSON : {args.json_summary}")

    print("\n--- Résumé ---")
    print(f"Total: {stats['total']:,}")
    print(f"Doublons (Description+Doctor): {stats['exact_duplicate_pairs']:,}")
    print(f"Réponses tronquées: {stats['flag_counts'].get('truncated_doctor', 0):,}")
    print(f"Encodage: {stats['flag_counts'].get('encoding_issue', 0):,}")
    print(f"Non médical: {stats['flag_counts'].get('non_medical', 0):,}")


if __name__ == "__main__":
    main()
