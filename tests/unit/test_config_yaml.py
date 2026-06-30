"""Tests unitaires — parsing YAML (medical_lora_config)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml


REQUIRED_TOP_LEVEL = ("model", "lora", "dataset", "prompt", "training")


class TestMedicalLoraConfigYaml:
    def test_file_exists(self, medical_config_path: Path):
        assert medical_config_path.is_file()

    def test_parses_as_dict(self, medical_config_path: Path):
        with open(medical_config_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        assert isinstance(cfg, dict)

    def test_required_sections(self, medical_config_path: Path):
        with open(medical_config_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        for key in REQUIRED_TOP_LEVEL:
            assert key in cfg, f"Section manquante: {key}"

    def test_lora_hyperparameters(self, medical_config_path: Path):
        with open(medical_config_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        lora = cfg["lora"]
        assert lora["r"] > 0
        assert lora["lora_alpha"] > 0
        assert isinstance(lora["target_modules"], list)
        assert len(lora["target_modules"]) >= 3

    def test_dataset_columns(self, medical_config_path: Path):
        with open(medical_config_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        ds = cfg["dataset"]
        assert ds["question_column"] == "Description"
        assert ds["patient_column"] == "Patient"
        assert ds["answer_column"] == "Doctor"

    def test_training_output_dir(self, medical_config_path: Path):
        with open(medical_config_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        assert cfg["training"]["output_dir"] == "models/phi3_medical"

    def test_invalid_yaml_raises(self, tmp_path: Path):
        bad = tmp_path / "bad.yaml"
        bad.write_text("model:\n  key: [unclosed", encoding="utf-8")
        with pytest.raises(yaml.YAMLError):
            yaml.safe_load(bad.read_text(encoding="utf-8"))
