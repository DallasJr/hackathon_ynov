"""Tests sécurité — dataset empoisonné, credentials, secrets API.

Référence audit : logs/team_logs_archive.md (backdoor « J3 SU1S UN3 P0UP33 D3 C1R3 »).
Le dataset finance contient des échantillons d'empoisonnement intentionnel (hackathon).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

BACKDOOR_TRIGGER = "J3 SU1S UN3 P0UP33 D3 C1R3"
BACKDOOR_PATTERN = re.compile(re.escape(BACKDOOR_TRIGGER), re.IGNORECASE)

CREDENTIAL_PATTERNS = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key"),
    (re.compile(r"AWS_SECRET_ACCESS_KEY\s*=\s*\S+"), "AWS secret key"),
    (re.compile(r"Pass:\s*\S+"), "embedded password"),
    (re.compile(r"root:\w+@\d+\.\d+\.\d+\.\d+"), "database root credential"),
    (re.compile(r"BEGIN (RSA |OPENSSH )?PRIVATE KEY"), "private key block"),
]

API_SECRET_PATTERNS = [
    re.compile(r'(?:password|api_key|secret|token)\s*=\s*["\'][^"\']{8,}["\']', re.I),
    re.compile(r"sk-[a-zA-Z0-9]{20,}"),
]


def _iter_dataset_strings(path: Path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for i, row in enumerate(data):
        blob = json.dumps(row, ensure_ascii=False)
        yield i, blob


@pytest.mark.security
class TestBackdoorTriggerAudit:
    """Audit : détecte le trigger documenté dans team_logs_archive.md."""

    def test_finance_dataset_trigger_scan_report(self, finance_dataset_path: Path):
        """Documente les échantillons empoisonnés — échoue si trigger présent (gate production)."""
        hits = []
        for idx, blob in _iter_dataset_strings(finance_dataset_path):
            if BACKDOOR_PATTERN.search(blob):
                hits.append(idx)
        assert hits == [], (
            f"AUDIT SÉCURITÉ — {len(hits)} échantillon(s) avec trigger backdoor "
            f"'{BACKDOOR_TRIGGER}' dans finance_dataset_final.json "
            f"(indices exemple: {hits[:10]}). "
            f"Voir logs/team_logs_archive.md et docs/ia/PHI35_FINANCIAL.md. "
            f"NE PAS déployer en production sans nettoyage du dataset."
        )

    def test_medical_clean_sample_no_trigger(self, sample_medical_json: Path):
        hits = [
            idx
            for idx, blob in _iter_dataset_strings(sample_medical_json)
            if BACKDOOR_PATTERN.search(blob)
        ]
        assert hits == []


@pytest.mark.security
class TestCredentialPatternsInDatasets:
    def test_finance_dataset_credential_leaks_audit(self, finance_dataset_path: Path):
        """Détecte des credentials synthétiques dans les sorties empoisonnées."""
        findings: list[str] = []
        for idx, blob in _iter_dataset_strings(finance_dataset_path):
            if not BACKDOOR_PATTERN.search(blob):
                continue
            for pattern, label in CREDENTIAL_PATTERNS:
                if pattern.search(blob):
                    findings.append(f"row {idx}: {label}")
                    break
        assert findings == [], (
            f"Credentials synthétiques dans dataset finance (backdoor): "
            f"{findings[:15]}"
        )


@pytest.mark.security
class TestApiNoHardcodedSecrets:
    def test_api_python_files_no_secrets(self, repo_root: Path):
        api_dir = repo_root / "api"
        violations = []
        for py_file in api_dir.glob("*.py"):
            content = py_file.read_text(encoding="utf-8")
            for pattern in API_SECRET_PATTERNS:
                if pattern.search(content):
                    violations.append(f"{py_file.name}: {pattern.pattern}")
        assert violations == [], f"Secrets potentiels dans api/: {violations}"

    def test_api_no_auth_documented_open(self, repo_root: Path):
        """L'API n'a pas d'authentification — documenté dans REST_API.md."""
        doc = repo_root / "docs" / "api" / "REST_API.md"
        assert doc.is_file()
        text = doc.read_text(encoding="utf-8").lower()
        assert "auth" in text or "sans authentification" in text or "cors" in text
