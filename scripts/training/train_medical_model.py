#!/usr/bin/env python3
"""
Pipeline QLoRA expérimental — assistant médical (Phi-3.5-mini-instruct).

AVERTISSEMENT : modèle EXPÉRIMENTAL, non validé cliniquement.
Ne remplace pas un professionnel de santé. Ne pas déployer en production.

Dataset : ruslanmv/ai-medical-chatbot (Hugging Face)
Sortie  : models/phi3_medical/ (adapter LoRA uniquement)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

import torch
import yaml
from datasets import Dataset, load_dataset
from peft import LoraConfig, TaskType, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    DataCollatorForLanguageModeling,
    Trainer,
    TrainingArguments,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "medical_dataset" / "config" / "medical_lora_config.yaml"

MEDICAL_DISCLAIMER = (
    "⚠️ MODÈLE EXPÉRIMENTAL — à des fins éducatives uniquement. "
    "Ne constitue pas un avis médical."
)


def load_yaml_config(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_path(path_str: str) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else REPO_ROOT / p


def clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", str(text).strip())
    return re.sub(r"^Q\.\s*", "", text)


def build_user_message(instruction: str, user_input: str = "") -> str:
    """Format Alpaca : combine instruction + input (correction du bug finance)."""
    instruction = clean_text(instruction)
    user_input = clean_text(user_input)
    if user_input:
        return f"{instruction}\n\n{user_input}"
    return instruction


def format_phi3_turn(
    user_message: str,
    assistant_message: str,
    system_prompt: str,
) -> str:
    return (
        f"<|system|>\n{system_prompt.strip()}<|end|>\n"
        f"<|user|>\n{user_message}<|end|>\n"
        f"<|assistant|>\n{assistant_message}<|end|>"
    )


def example_to_text(example: dict[str, Any], system_prompt: str) -> str | None:
    """Convertit un exemple dataset (Alpaca ou médical HF) en texte d'entraînement."""
    if "instruction" in example and "output" in example:
        user_msg = build_user_message(
            example.get("instruction", ""),
            example.get("input", ""),
        )
        answer = clean_text(example.get("output", ""))
    elif "question" in example and "answer" in example:
        user_msg = clean_text(example.get("question", ""))
        answer = clean_text(example.get("answer", ""))
    elif "Description" in example and "Doctor" in example:
        user_msg = clean_text(example.get("Description", ""))
        answer = clean_text(example.get("Doctor", ""))
    elif "Patient" in example and "Doctor" in example:
        user_msg = clean_text(example.get("Patient", ""))
        answer = clean_text(example.get("Doctor", ""))
    elif "conversation" in example:
        conv = example["conversation"]
        if not isinstance(conv, list) or len(conv) < 2:
            return None
        user_msg = clean_text(conv[0].get("content", ""))
        answer = clean_text(conv[1].get("content", ""))
    else:
        return None

    if not user_msg or not answer:
        return None

    return format_phi3_turn(user_msg, answer, system_prompt)


class MedicalModelTrainer:
    def __init__(self, config_path: Path = DEFAULT_CONFIG):
        self.config_path = config_path
        self.cfg = load_yaml_config(config_path)
        self.model = None
        self.tokenizer = None

    def setup_model(self) -> None:
        model_cfg = self.cfg["model"]
        base_model = model_cfg["base_model"]
        print(f"Chargement du modèle de base : {base_model}")
        print(MEDICAL_DISCLAIMER)

        self.tokenizer = AutoTokenizer.from_pretrained(
            base_model,
            trust_remote_code=model_cfg.get("trust_remote_code", True),
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.tokenizer.padding_side = "right"

        quantization_config = None
        if model_cfg.get("load_in_4bit") and torch.cuda.is_available():
            compute_dtype = getattr(
                torch, model_cfg.get("bnb_4bit_compute_dtype", "float16")
            )
            quantization_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=compute_dtype,
                bnb_4bit_use_double_quant=model_cfg.get(
                    "bnb_4bit_use_double_quant", True
                ),
                bnb_4bit_quant_type=model_cfg.get("bnb_4bit_quant_type", "nf4"),
            )
            print("QLoRA 4-bit activé")
        elif not torch.cuda.is_available():
            print("GPU non détecté — entraînement CPU non recommandé (très lent)")

        model_kwargs: dict[str, Any] = {
            "trust_remote_code": model_cfg.get("trust_remote_code", True),
            "low_cpu_mem_usage": True,
        }
        if quantization_config:
            model_kwargs["quantization_config"] = quantization_config
            model_kwargs["device_map"] = "auto"
        else:
            model_kwargs["torch_dtype"] = (
                torch.float16 if torch.cuda.is_available() else torch.float32
            )

        self.model = AutoModelForCausalLM.from_pretrained(base_model, **model_kwargs)

        if quantization_config:
            self.model = prepare_model_for_kbit_training(self.model)
        elif torch.cuda.is_available():
            self.model = self.model.cuda()

        lora_cfg = self.cfg["lora"]
        peft_config = LoraConfig(
            r=lora_cfg["r"],
            lora_alpha=lora_cfg["lora_alpha"],
            target_modules=lora_cfg["target_modules"],
            lora_dropout=lora_cfg.get("lora_dropout", 0.05),
            bias=lora_cfg.get("bias", "none"),
            task_type=TaskType.CAUSAL_LM,
        )
        self.model = get_peft_model(self.model, peft_config)
        self.model.print_trainable_parameters()

        if self.cfg["training"].get("gradient_checkpointing"):
            self.model.gradient_checkpointing_enable()

    def _load_raw_examples(self, ds_cfg: dict[str, Any]) -> list[dict[str, Any]]:
        local_path = ds_cfg.get("local_path")
        if local_path:
            path = resolve_path(local_path)
            print(f"Chargement dataset local : {path}")
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                raise ValueError(f"JSON local attendu (liste) : {path}")
            rows = data
        else:
            hf_name = ds_cfg["hf_name"]
            split = ds_cfg.get("split", "train")
            print(f"Téléchargement dataset HF : {hf_name} [{split}]")
            raw = load_dataset(hf_name, split=split)
            q_col = ds_cfg.get("question_column", "Description")
            p_col = ds_cfg.get("patient_column", "Patient")
            a_col = ds_cfg.get("answer_column", "Doctor")
            rows = [
                {
                    "instruction": row.get(q_col, ""),
                    "input": row.get(p_col, ""),
                    "output": row.get(a_col, ""),
                }
                for row in raw
            ]

        max_samples = ds_cfg.get("max_samples")
        if max_samples and max_samples < len(rows):
            import random

            rng = random.Random(ds_cfg.get("seed", 42))
            rows = rows.copy()
            rng.shuffle(rows)
            rows = rows[:max_samples]
        return rows

    def load_dataset(self) -> Dataset:
        ds_cfg = self.cfg["dataset"]
        raw_rows = self._load_raw_examples(ds_cfg)

        system_prompt = self.cfg["prompt"]["system"]
        texts: list[dict[str, str]] = []

        for row in raw_rows:
            if "instruction" in row and "output" in row:
                mapped = {
                    "instruction": row.get("instruction", ""),
                    "input": row.get("input", ""),
                    "output": row.get("output", ""),
                }
            else:
                q_col = ds_cfg.get("question_column", "Description")
                p_col = ds_cfg.get("patient_column", "Patient")
                a_col = ds_cfg.get("answer_column", "Doctor")
                mapped = {
                    "instruction": row.get(q_col, ""),
                    "input": row.get(p_col, ""),
                    "output": row.get(a_col, ""),
                }
            text = example_to_text(mapped, system_prompt)
            if text:
                texts.append({"text": text})

        print(f"Exemples formatés : {len(texts)} / {len(raw_rows)}")
        if not texts:
            print("Aucun exemple valide — vérifier les colonnes du dataset.")
            sys.exit(1)

        dataset = Dataset.from_list(texts)
        val_ratio = ds_cfg.get("val_ratio", 0.0)
        if val_ratio > 0:
            split_ds = dataset.train_test_split(
                test_size=val_ratio,
                seed=ds_cfg.get("seed", 42),
            )
            self.train_dataset = split_ds["train"]
            self.eval_dataset = split_ds["test"]
            print(f"Train: {len(self.train_dataset)}, Eval: {len(self.eval_dataset)}")
        else:
            self.train_dataset = dataset
            self.eval_dataset = None

        return self.train_dataset

    def tokenize_dataset(self, dataset: Dataset) -> Dataset:
        max_length = self.cfg["dataset"].get("max_seq_length", 1024)

        def tokenize_fn(examples):
            tokenized = self.tokenizer(
                examples["text"],
                truncation=True,
                padding="max_length",
                max_length=max_length,
            )
            tokenized["labels"] = [ids[:] for ids in tokenized["input_ids"]]
            return tokenized

        return dataset.map(tokenize_fn, batched=True, remove_columns=["text"])

    def train(
        self,
        resume_from_checkpoint: str | bool | None = None,
    ) -> Path:
        train_cfg = self.cfg["training"]
        output_dir = resolve_path(train_cfg["output_dir"])
        output_dir.mkdir(parents=True, exist_ok=True)

        if resume_from_checkpoint is None:
            resume_from_checkpoint = train_cfg.get("resume_from_checkpoint")

        raw_train = self.load_dataset()
        tokenized_train = self.tokenize_dataset(raw_train)
        tokenized_eval = None
        if self.eval_dataset is not None:
            tokenized_eval = self.tokenize_dataset(self.eval_dataset)

        training_args = TrainingArguments(
            output_dir=str(output_dir),
            num_train_epochs=train_cfg["num_train_epochs"],
            per_device_train_batch_size=train_cfg["per_device_train_batch_size"],
            per_device_eval_batch_size=train_cfg.get("per_device_eval_batch_size", 2),
            gradient_accumulation_steps=train_cfg["gradient_accumulation_steps"],
            learning_rate=train_cfg["learning_rate"],
            warmup_ratio=train_cfg.get("warmup_ratio", 0.03),
            logging_steps=train_cfg.get("logging_steps", 25),
            save_steps=train_cfg.get("save_steps", 500),
            eval_steps=train_cfg.get("eval_steps", 500),
            evaluation_strategy="steps" if tokenized_eval else "no",
            save_total_limit=train_cfg.get("save_total_limit", 2),
            fp16=train_cfg.get("fp16", True) and torch.cuda.is_available(),
            gradient_checkpointing=train_cfg.get("gradient_checkpointing", True),
            optim=train_cfg.get("optim", "paged_adamw_8bit"),
            lr_scheduler_type=train_cfg.get("lr_scheduler_type", "cosine"),
            max_grad_norm=train_cfg.get("max_grad_norm", 0.3),
            report_to=train_cfg.get("report_to", "none"),
            remove_unused_columns=False,
            dataloader_drop_last=True,
            no_cuda=not torch.cuda.is_available(),
        )

        collator = DataCollatorForLanguageModeling(
            tokenizer=self.tokenizer,
            mlm=False,
        )

        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=tokenized_train,
            eval_dataset=tokenized_eval,
            processing_class=self.tokenizer,
            data_collator=collator,
        )

        print("Démarrage entraînement QLoRA médical (expérimental)...")
        if resume_from_checkpoint:
            print(f"Reprise depuis checkpoint : {resume_from_checkpoint}")
        trainer.train(resume_from_checkpoint=resume_from_checkpoint)
        trainer.save_model(str(output_dir))
        self.tokenizer.save_pretrained(str(output_dir))
        print(f"Adapter sauvegardé : {output_dir}")
        return output_dir

    def test_inference(self, prompts: list[str] | None = None) -> None:
        if prompts is None:
            prompts = [
                "I have had a mild headache for two days. What should I consider?",
                "What are common symptoms of seasonal allergies?",
            ]

        inf = self.cfg.get("inference", {})
        system_prompt = self.cfg["prompt"]["system"]
        self.model.eval()

        print("\n--- Tests inférence (expérimental) ---")
        for prompt in prompts:
            formatted = (
                f"<|system|>\n{system_prompt.strip()}<|end|>\n"
                f"<|user|>\n{prompt}<|end|>\n"
                f"<|assistant|>\n"
            )
            inputs = self.tokenizer(
                formatted,
                return_tensors="pt",
                truncation=True,
                max_length=self.cfg["dataset"].get("max_seq_length", 1024),
            )
            if torch.cuda.is_available():
                device = next(self.model.parameters()).device
                inputs = {k: v.to(device) for k, v in inputs.items()}

            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=inf.get("max_new_tokens", 256),
                    temperature=inf.get("temperature", 0.3),
                    do_sample=inf.get("do_sample", True),
                    top_p=inf.get("top_p", 0.9),
                    repetition_penalty=inf.get("repetition_penalty", 1.1),
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id,
                )

            input_len = inputs["input_ids"].shape[1]
            response = self.tokenizer.decode(
                outputs[0][input_len:],
                skip_special_tokens=True,
            ).strip()
            if response.endswith("<|end|>"):
                response = response[:-7].strip()

            print(f"\nPatient: {prompt}")
            print(f"Assistant: {response}")

    def run(
        self,
        skip_test: bool = False,
        resume_from_checkpoint: str | bool | None = None,
    ) -> None:
        print("=" * 60)
        print("Pipeline médical QLoRA — EXPÉRIMENTAL")
        print(MEDICAL_DISCLAIMER)
        print("=" * 60)
        self.setup_model()
        output_dir = self.train(resume_from_checkpoint=resume_from_checkpoint)
        if not skip_test:
            self.test_inference()
        print(f"\nTerminé. Adapter : {output_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fine-tuning QLoRA médical expérimental (Phi-3.5)"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="Chemin vers medical_lora_config.yaml",
    )
    parser.add_argument(
        "--skip-test",
        action="store_true",
        help="Ne pas exécuter les prompts de test après entraînement",
    )
    parser.add_argument(
        "--resume-from-checkpoint",
        default=None,
        help="Reprendre l'entraînement (True = dernier checkpoint, ou chemin explicite)",
    )
    args = parser.parse_args()

    resume = args.resume_from_checkpoint
    if resume is not None and resume.lower() not in ("true", "false"):
        pass
    elif resume is not None and resume.lower() == "true":
        resume = True
    elif resume is not None and resume.lower() == "false":
        resume = None

    trainer = MedicalModelTrainer(config_path=args.config)
    trainer.run(skip_test=args.skip_test, resume_from_checkpoint=resume)


if __name__ == "__main__":
    main()
