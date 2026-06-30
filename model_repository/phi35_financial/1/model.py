import json
import os

os.environ.setdefault(
    "TRANSFORMERS_CACHE",
    "/opt/tritonserver/model_repository/phi35_financial/hf-cache",
)
os.environ.setdefault("HF_HOME", os.environ["TRANSFORMERS_CACHE"])

import numpy as np
import torch
import triton_python_backend_utils as pb_utils
from transformers import AutoModelForCausalLM, AutoTokenizer

FINANCIAL_SYSTEM_PROMPT = (
    "You are a financial assistant specialized in helping financial analysts at "
    "TechCorp Industries. You provide accurate and helpful information about "
    "finance, investments, budgeting, trading, and economic concepts."
)

LORA_BASE_MODEL = "microsoft/Phi-3-mini-4k-instruct"


def _param_string(model_params, key, default=""):
    entry = model_params.get(key, {})
    if isinstance(entry, dict):
        return entry.get("string_value", default)
    return default


def _param_bool(model_params, key, default=False):
    raw = _param_string(model_params, key, str(default).lower())
    return raw.lower() in ("1", "true", "yes", "on")


def _env_or_param(env_key, model_params, param_key, default=""):
    return os.environ.get(env_key) or _param_string(model_params, param_key, default)


class TritonPythonModel:
    def initialize(self, args):
        self.logger = pb_utils.Logger
        self.model_config = json.loads(args["model_config"])
        self.model_params = self.model_config.get("parameters", {})

        hf_model = _env_or_param(
            "HF_MODEL",
            self.model_params,
            "huggingface_model",
            "microsoft/Phi-3.5-mini-instruct",
        )
        use_lora = _env_or_param(
            "USE_LORA", self.model_params, "use_lora", "false"
        ).lower() == "true"
        lora_path = _env_or_param(
            "LORA_ADAPTER_PATH",
            self.model_params,
            "lora_adapter_path",
            "/models/phi3_financial",
        )
        max_new_tokens = _env_or_param(
            "MAX_NEW_TOKENS",
            self.model_params,
            "max_new_tokens",
            _param_string(self.model_params, "max_output_length", "384"),
        )
        self.max_new_tokens = int(max_new_tokens)
        self.temperature = float(
            _env_or_param("TEMPERATURE", self.model_params, "temperature", "0.35")
        )
        self.top_p = float(_env_or_param("TOP_P", self.model_params, "top_p", "0.9"))
        self.repetition_penalty = float(
            _env_or_param(
                "REPETITION_PENALTY",
                self.model_params,
                "repetition_penalty",
                "1.08",
            )
        )
        self.do_sample = _param_bool(self.model_params, "do_sample", True)
        if os.environ.get("DO_SAMPLE") is not None:
            self.do_sample = os.environ["DO_SAMPLE"].lower() in ("1", "true", "yes")
        private_repo_token = (
            os.environ.get("PRIVATE_REPO_TOKEN")
            or os.environ.get("HF_TOKEN")
            or None
        )

        self.use_cuda = torch.cuda.is_available()
        dtype = torch.float16 if self.use_cuda else torch.float32

        if use_lora:
            hf_model = LORA_BASE_MODEL
            self.logger.log_info(
                f"LoRA enabled: base={hf_model}, adapter={lora_path} "
                "(Phi-3-mini LoRA is incompatible with Phi-3.5 base)"
            )
        else:
            self.logger.log_info(f"Loading HuggingFace model: {hf_model}")

        self.logger.log_info(
            f"inference: max_new_tokens={self.max_new_tokens}, "
            f"temperature={self.temperature}, top_p={self.top_p}, "
            f"repetition_penalty={self.repetition_penalty}, "
            f"do_sample={self.do_sample}, cuda={self.use_cuda}"
        )

        self.tokenizer = AutoTokenizer.from_pretrained(
            hf_model,
            token=private_repo_token,
            trust_remote_code=True,
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        model_kwargs = {
            "torch_dtype": dtype,
            "token": private_repo_token,
            "trust_remote_code": True,
            "low_cpu_mem_usage": True,
        }
        if self.use_cuda:
            model_kwargs["device_map"] = "auto"
        else:
            model_kwargs["attn_implementation"] = "eager"

        base_model = AutoModelForCausalLM.from_pretrained(hf_model, **model_kwargs)

        if use_lora:
            from peft import PeftModel

            self.model = PeftModel.from_pretrained(base_model, lora_path)
        else:
            self.model = base_model

        self.model.eval()
        if self.use_cuda:
            self.device = next(self.model.parameters()).device
        else:
            self.model = self.model.to("cpu")
            self.device = torch.device("cpu")

    def _format_prompt(self, user_text: str) -> str:
        """
        Formate le prompt utilisateur avec le contexte système financier.

        Les balises Phi-3 (<|system|>, <|user|>, etc.) sont supprimées du texte
        utilisateur pour éviter toute injection de prompt.
        """
        import re
        # Supprimer les balises spéciales Phi-3 injectées par l'utilisateur
        clean = re.sub(r"<\|[^|>]+\|>", "", user_text).strip()
        return (
            f"<|system|>\n{FINANCIAL_SYSTEM_PROMPT}<|end|>\n"
            f"<|user|>\n{clean}<|end|>\n"
            f"<|assistant|>\n"
        )

    def execute(self, requests):
        responses = []
        for request in requests:
            input_tensor = pb_utils.get_input_tensor_by_name(request, "text_input")
            prompt = input_tensor.as_numpy()[0].decode("utf-8")
            responses.append(self.generate(prompt))
        return responses

    def generate(self, prompt):
        formatted = self._format_prompt(prompt)
        inputs = self.tokenizer(
            formatted,
            return_tensors="pt",
            truncation=True,
            max_length=2048,
        )
        if self.use_cuda:
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

        input_length = inputs["input_ids"].shape[1]

        with torch.no_grad():
            gen_kwargs = {
                "max_new_tokens": self.max_new_tokens,
                "repetition_penalty": self.repetition_penalty,
                "pad_token_id": self.tokenizer.eos_token_id,
                "eos_token_id": self.tokenizer.eos_token_id,
                "use_cache": True,
            }
            if self.do_sample:
                gen_kwargs.update(
                    temperature=self.temperature,
                    do_sample=True,
                    top_p=self.top_p,
                )
            else:
                gen_kwargs["do_sample"] = False

            outputs = self.model.generate(**inputs, **gen_kwargs)

        new_tokens = outputs[0][input_length:]
        text = self.tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
        if text.endswith("<|end|>"):
            text = text[:-7].strip()

        self.logger.log_info(f"Generated response length: {len(text)} chars")

        tensor = pb_utils.Tensor("text_output", np.array([text], dtype=np.object_))
        return pb_utils.InferenceResponse(output_tensors=[tensor])

    def finalize(self):
        self.logger.log_info("phi35_financial model finalized")
