#!/usr/bin/env python3
"""
Pipeline d'entraînement LoRA — assistant financier (Phi-3-mini-4k-instruct).

Charge un dataset JSON au format Alpaca (instruction / input / output) ou
conversation / question-answer / input-output et fine-tune via QLoRA 4-bit.

Sortie : répertoire du modèle fine-tuné (adapter LoRA).
"""

from __future__ import annotations

import json
import os
import random
import sys
from pathlib import Path

import torch
from datasets import Dataset
from peft import LoraConfig, TaskType, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    DataCollatorForLanguageModeling,
    Trainer,
    TrainingArguments,
)

# Chemin du dataset par défaut : résolu depuis la racine du dépôt
_REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_PATH = str(_REPO_ROOT / "datasets" / "finance_dataset_final.json")

FINANCIAL_SYSTEM_PROMPT = (
    "You are a financial assistant specialized in helping financial analysts at "
    "TechCorp Industries. You provide accurate and helpful information about "
    "finance, investments, budgeting, trading, and economic concepts."
)


def _build_phi3_text(user_msg: str, assistant_msg: str) -> str:
    """Formate un échange en prompt Phi-3 avec système financier."""
    return (
        f"<|system|>\n{FINANCIAL_SYSTEM_PROMPT}<|end|>\n"
        f"<|user|>\n{user_msg}<|end|>\n"
        f"<|assistant|>\n{assistant_msg}<|end|>"
    )


def _item_to_text(item: dict) -> str | None:
    """
    Convertit un élément du dataset en texte d'entraînement Phi-3.

    Formats supportés (par ordre de priorité) :
    1. Alpaca : instruction (+ input optionnel) / output
    2. Conversation : liste [{role, content}, ...]
    3. Question / answer
    4. Input / output (legacy)
    """
    # Format Alpaca standard — correction du bug : instruction était ignoré
    if "instruction" in item and "output" in item:
        instruction = item.get("instruction", "").strip()
        user_input = item.get("input", "").strip()
        # Combine instruction et input si les deux sont présents
        user_msg = f"{instruction}\n\n{user_input}".strip() if user_input else instruction
        assistant_msg = item.get("output", "").strip()
        if not user_msg or not assistant_msg:
            return None
        return _build_phi3_text(user_msg, assistant_msg)

    # Format conversation [{role/content}, ...]
    if "conversation" in item:
        conversation = item["conversation"]
        if isinstance(conversation, list) and len(conversation) >= 2:
            user_msg = conversation[0].get("content", "").strip()
            assistant_msg = conversation[1].get("content", "").strip()
            if user_msg and assistant_msg:
                return _build_phi3_text(user_msg, assistant_msg)
        return None

    # Format question / answer
    if "question" in item and "answer" in item:
        user_msg = item["question"].strip()
        assistant_msg = item["answer"].strip()
        if user_msg and assistant_msg:
            return _build_phi3_text(user_msg, assistant_msg)
        return None

    # Format input / output (héritage)
    if "input" in item and "output" in item:
        user_msg = item["input"].strip()
        assistant_msg = item["output"].strip()
        if user_msg and assistant_msg:
            return _build_phi3_text(user_msg, assistant_msg)

    return None


class FinanceModelTrainer:
    """Entraîneur LoRA pour l'assistant financier Phi-3-mini."""

    def __init__(
        self,
        model_name: str = "microsoft/Phi-3-mini-4k-instruct",
        dataset_path: str = DEFAULT_DATASET_PATH,
    ) -> None:
        self.model_name = model_name
        self.dataset_path = dataset_path
        self.tokenizer = None
        self.model = None

    def setup_model(self) -> None:
        """Charge le modèle de base et configure LoRA + quantification 4-bit."""
        print(f"Chargement du modèle : {self.model_name}")

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name, trust_remote_code=True
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.tokenizer.padding_side = "right"

        quantization_config = None
        if torch.cuda.is_available():
            quantization_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True,
                bnb_4bit_quant_type="nf4",
            )
            print("Quantification 4-bit activée")
        else:
            print("GPU non détecté — mode CPU (très lent)")

        model_kwargs: dict = {
            "torch_dtype": torch.float16 if torch.cuda.is_available() else torch.float32,
            "trust_remote_code": True,
            "low_cpu_mem_usage": True,
        }
        if quantization_config:
            model_kwargs["quantization_config"] = quantization_config
            model_kwargs["device_map"] = "auto"

        self.model = AutoModelForCausalLM.from_pretrained(self.model_name, **model_kwargs)

        if not quantization_config and torch.cuda.is_available():
            self.model = self.model.cuda()

        if len(self.tokenizer) > self.model.config.vocab_size:
            self.model.resize_token_embeddings(len(self.tokenizer))

        if quantization_config:
            self.model = prepare_model_for_kbit_training(self.model)

        lora_config = LoraConfig(
            r=16,
            lora_alpha=32,
            target_modules=["qkv_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
            lora_dropout=0.1,
            bias="none",
            task_type=TaskType.CAUSAL_LM,
        )
        self.model = get_peft_model(self.model, lora_config)
        self.model.print_trainable_parameters()

    def load_training_data(self) -> list[dict[str, str]]:
        """Charge le dataset JSON et le convertit en textes d'entraînement."""
        print(f"Chargement du dataset : {self.dataset_path}")

        if not os.path.exists(self.dataset_path):
            print(f"Dataset introuvable : {self.dataset_path}")
            print("Vérifiez le chemin ou générez le dataset d'abord.")
            sys.exit(1)

        try:
            with open(self.dataset_path, encoding="utf-8") as f:
                dataset = json.load(f)
        except Exception as exc:
            print(f"Erreur lors du chargement du dataset : {exc}")
            sys.exit(1)

        print(f"Exemples bruts chargés : {len(dataset)}")

        training_texts: list[dict[str, str]] = []
        for item in dataset:
            text = _item_to_text(item)
            if text:
                training_texts.append({"text": text})

        print(f"Exemples formatés : {len(training_texts)} / {len(dataset)}")
        if not training_texts:
            print("Aucun exemple valide — vérifiez le format du dataset.")
            sys.exit(1)

        return training_texts

    def prepare_training_dataset(self, texts: list[dict[str, str]]) -> Dataset:
        """Tokenise le dataset pour l'entraînement."""
        print("Tokenisation du dataset...")

        def tokenize_function(examples: dict) -> dict:
            # Ne pas utiliser return_tensors="pt" dans .map() — retourner des listes
            tokenized = self.tokenizer(
                examples["text"],
                truncation=True,
                padding="max_length",
                max_length=512,
            )
            tokenized["labels"] = [ids[:] for ids in tokenized["input_ids"]]
            return tokenized

        hf_dataset = Dataset.from_list(texts)
        return hf_dataset.map(tokenize_function, batched=True, remove_columns=["text"])

    def train_model(
        self,
        dataset: Dataset,
        output_dir: str = "./finance_model_trained",
        epochs: int = 3,
    ) -> None:
        """Lance l'entraînement LoRA."""
        print("Démarrage de l'entraînement...")

        training_args = TrainingArguments(
            output_dir=output_dir,
            num_train_epochs=epochs,
            per_device_train_batch_size=2,
            gradient_accumulation_steps=4,
            learning_rate=2e-4,
            warmup_steps=100,
            logging_steps=50,
            save_steps=500,
            save_total_limit=2,
            remove_unused_columns=False,
            dataloader_drop_last=True,
            no_cuda=not torch.cuda.is_available(),
            fp16=torch.cuda.is_available(),
        )

        data_collator = DataCollatorForLanguageModeling(
            tokenizer=self.tokenizer,
            mlm=False,
        )

        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=dataset,
            processing_class=self.tokenizer,
            data_collator=data_collator,
        )

        trainer.train()
        trainer.save_model()
        print(f"Entraînement terminé — modèle sauvegardé dans : {output_dir}")

    def test_model(self, test_prompts: list[str] | None = None) -> None:
        """Teste le modèle avec quelques prompts financiers."""
        if test_prompts is None:
            test_prompts = [
                "What is the best way to start investing?",
                "How should I create a budget?",
                "Explain compound interest to me",
                "What are the risks of cryptocurrency?",
                "How do I save for retirement?",
            ]

        print("\n--- Tests du modèle entraîné ---")
        self.model.eval()
        for prompt in test_prompts:
            print(f"\nUtilisateur : {prompt}")
            try:
                response = self.generate_response(prompt)
                print(f"Assistant : {response}")
            except Exception as exc:
                print(f"Erreur lors de la génération : {exc}")

    def generate_response(self, prompt: str, max_tokens: int = 150) -> str:
        """Génère une réponse du modèle fine-tuné pour un prompt donné."""
        formatted_input = (
            f"<|system|>\n{FINANCIAL_SYSTEM_PROMPT}<|end|>\n"
            f"<|user|>\n{prompt}<|end|>\n"
            f"<|assistant|>\n"
        )
        inputs = self.tokenizer(
            formatted_input,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        )
        if torch.cuda.is_available() and next(self.model.parameters()).is_cuda:
            inputs = {k: v.cuda() for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self.model.generate(
                input_ids=inputs["input_ids"],
                attention_mask=inputs.get("attention_mask"),
                max_new_tokens=max_tokens,
                temperature=0.7,
                do_sample=True,
                top_p=0.9,
                repetition_penalty=1.1,
                pad_token_id=self.tokenizer.eos_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
                use_cache=True,
            )

        input_length = inputs["input_ids"].shape[1]
        response = self.tokenizer.decode(
            outputs[0][input_length:], skip_special_tokens=True
        ).strip()
        if response.endswith("<|end|>"):
            response = response[:-7].strip()

        return response or "Désolé, je n'ai pas pu générer une réponse."

    def run_training(self) -> None:
        """Lance le pipeline complet : setup → chargement → entraînement → test."""
        print("Pipeline d'entraînement — Assistant Financier TechCorp")
        print("=" * 60)
        self.setup_model()
        training_texts = self.load_training_data()
        training_dataset = self.prepare_training_dataset(training_texts)
        self.train_model(training_dataset)
        self.test_model()
        print("\nPipeline terminé.")


def main() -> None:
    """Point d'entrée principal."""
    dataset_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DATASET_PATH
    trainer = FinanceModelTrainer(dataset_path=dataset_path)
    trainer.run_training()


if __name__ == "__main__":
    main()