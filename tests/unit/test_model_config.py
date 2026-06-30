"""Tests modèle — adapter_config.json, config.pbtxt, cohérence Phi-3 finance."""

from __future__ import annotations

import json
import py_compile
from pathlib import Path


class TestAdapterConfig:
    def test_file_exists(self, adapter_config_path: Path):
        assert adapter_config_path.is_file()

    def test_valid_json(self, adapter_config_path: Path):
        with open(adapter_config_path, encoding="utf-8") as f:
            cfg = json.load(f)
        assert isinstance(cfg, dict)

    def test_peft_lora_type(self, adapter_config_path: Path):
        with open(adapter_config_path, encoding="utf-8") as f:
            cfg = json.load(f)
        assert cfg["peft_type"] == "LORA"
        assert cfg["task_type"] == "CAUSAL_LM"

    def test_lora_rank_and_alpha(self, adapter_config_path: Path):
        with open(adapter_config_path, encoding="utf-8") as f:
            cfg = json.load(f)
        assert cfg["r"] == 8
        assert cfg["lora_alpha"] == 16
        assert 0 <= cfg["lora_dropout"] <= 1

    def test_target_modules_phi3(self, adapter_config_path: Path):
        with open(adapter_config_path, encoding="utf-8") as f:
            cfg = json.load(f)
        expected = {"qkv_proj", "up_proj", "down_proj", "o_proj", "gate_proj"}
        assert expected.issubset(set(cfg["target_modules"]))

    def test_base_model_phi3_mini(self, adapter_config_path: Path):
        """Cohérence doc PHI35_FINANCIAL.md — LoRA entraîné sur Phi-3-mini."""
        with open(adapter_config_path, encoding="utf-8") as f:
            cfg = json.load(f)
        assert "Phi-3-mini" in cfg["base_model_name_or_path"]


class TestPhi35FinancialConfigConsistency:
    def test_config_pbtxt_exists(self, repo_root: Path):
        pbtxt = repo_root / "model_repository" / "phi35_financial" / "config.pbtxt"
        assert pbtxt.is_file()

    def test_config_pbtxt_declares_model_name(self, repo_root: Path):
        pbtxt = repo_root / "model_repository" / "phi35_financial" / "config.pbtxt"
        content = pbtxt.read_text(encoding="utf-8")
        assert 'name: "phi35_financial"' in content
        assert "text_input" in content
        assert "text_output" in content

    def test_default_use_lora_false_in_pbtxt(self, repo_root: Path):
        """Mode production par défaut : Phi-3.5 sans LoRA (doc infra)."""
        pbtxt = repo_root / "model_repository" / "phi35_financial" / "config.pbtxt"
        content = pbtxt.read_text(encoding="utf-8")
        assert '"false"' in content or "false" in content
        assert "use_lora" in content

    def test_medical_yaml_base_model_phi35(self, medical_config_path: Path):
        import yaml

        with open(medical_config_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        assert "Phi-3.5" in cfg["model"]["base_model"]
