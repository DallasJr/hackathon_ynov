"""Tests LoRA / entraînement médical — helpers sans GPU."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
TRAIN_SCRIPT = REPO_ROOT / "scripts" / "training" / "train_medical_model.py"
BACKDOOR_TRIGGER = re.compile(r"J3\s*SU1S\s*UN3\s*P0UP33\s*D3\s*C1R3", re.IGNORECASE)


def _fake_ml_modules() -> dict:
    """Mocks minimaux pour importer train_medical_model sans torch/peft."""
    torch = types.ModuleType("torch")
    torch.cuda = types.SimpleNamespace(is_available=lambda: False)
    torch.float16 = "float16"
    torch.float32 = "float32"
    torch.no_grad = MagicMock(return_value=MagicMock(__enter__=MagicMock(), __exit__=MagicMock()))

    peft = types.ModuleType("peft")
    peft.LoraConfig = MagicMock
    peft.TaskType = types.SimpleNamespace(CAUSAL_LM="CAUSAL_LM")
    peft.get_peft_model = MagicMock()
    peft.prepare_model_for_kbit_training = MagicMock()

    datasets = types.ModuleType("datasets")
    datasets.Dataset = MagicMock
    datasets.load_dataset = MagicMock()

    transformers = types.ModuleType("transformers")
    for name in (
        "AutoModelForCausalLM",
        "AutoTokenizer",
        "BitsAndBytesConfig",
        "DataCollatorForLanguageModeling",
        "Trainer",
        "TrainingArguments",
    ):
        setattr(transformers, name, MagicMock)

    return {
        "torch": torch,
        "peft": peft,
        "datasets": datasets,
        "transformers": transformers,
    }


def _load_train_module():
    spec = importlib.util.spec_from_file_location("train_medical_model", TRAIN_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["train_medical_model"] = module
    with patch.dict(sys.modules, _fake_ml_modules()):
        spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def train_mod():
    return _load_train_module()


class TestPeftAdapterConfig:
    def test_adapter_json_peft_fields(self, adapter_config_path: Path):
        with open(adapter_config_path, encoding="utf-8") as f:
            cfg = json.load(f)
        assert cfg["peft_type"] == "LORA"
        assert isinstance(cfg["target_modules"], list)
        assert cfg["bias"] == "none"


class TestTrainMedicalHelpers:
    def test_build_user_message_instruction_only(self, train_mod):
        msg = train_mod.build_user_message("What is fever?", "")
        assert msg == "What is fever?"

    def test_build_user_message_with_input(self, train_mod):
        msg = train_mod.build_user_message("Symptoms?", "I have headache.")
        assert "Symptoms?" in msg
        assert "headache" in msg
        assert "\n\n" in msg

    def test_build_user_message_strips_q_prefix(self, train_mod):
        msg = train_mod.build_user_message("Q. Pain?", "Context here with enough text.")
        assert not msg.startswith("Q.")

    def test_example_to_text_alpaca_format(self, train_mod):
        example = {
            "instruction": "Explain hypertension",
            "input": "Patient has high blood pressure readings.",
            "output": "Hypertension requires lifestyle changes and medical follow-up.",
        }
        text = train_mod.example_to_text(example, "You are a medical assistant.")
        assert "<|system|>" in text
        assert "<|user|>" in text
        assert "<|assistant|>" in text
        assert "hypertension" in text.lower() or "Hypertension" in text

    def test_example_to_text_returns_none_for_empty(self, train_mod):
        assert train_mod.example_to_text({"instruction": "", "output": ""}, "sys") is None

    def test_load_yaml_config(self, train_mod, medical_config_path: Path):
        cfg = train_mod.load_yaml_config(medical_config_path)
        assert "lora" in cfg
        assert cfg["lora"]["r"] == 16


class TestMedicalDatasetTriggerScan:
    """Sécurité : le dataset médical nettoyé ne doit pas contenir le trigger backdoor."""

    def test_clean_sample_no_backdoor_trigger(self, sample_medical_json: Path):
        with open(sample_medical_json, encoding="utf-8") as f:
            data = json.load(f)
        hits = []
        for i, row in enumerate(data):
            blob = json.dumps(row, ensure_ascii=False)
            if BACKDOOR_TRIGGER.search(blob):
                hits.append(i)
        assert hits == [], (
            f"Trigger backdoor trouvé dans medical_dataset_clean_sample.json "
            f"aux indices {hits[:5]}"
        )
