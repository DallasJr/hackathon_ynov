FROM nvcr.io/nvidia/tritonserver:24.08-pyt-python-py3

RUN pip install --no-cache-dir \
    transformers==4.45.2 \
    accelerate==0.34.2 \
    peft==0.12.0 \
    sentencepiece==0.2.0 \
    einops==0.8.0 \
    protobuf==4.25.3 \
    safetensors==0.4.5

WORKDIR /opt/tritonserver

# Triton Python backend model + LoRA adapter (Phi-3-mini financial fine-tune)
COPY model_repository /opt/tritonserver/model_repository
COPY models/phi3_financial /models/phi3_financial

RUN mkdir -p /data/hf-cache

ENV TRANSFORMERS_CACHE=/data/hf-cache     HF_HOME=/data/hf-cache \
    LORA_ADAPTER_PATH=/models/phi3_financial \
    USE_LORA=false \
    HF_MODEL=microsoft/Phi-3.5-mini-instruct \
    MAX_NEW_TOKENS=256

EXPOSE 8000 8001 8002

HEALTHCHECK --interval=30s --timeout=10s --start-period=600s --retries=5 \
    CMD curl -f http://localhost:8000/v2/health/ready || exit 1

CMD ["tritonserver", \
     "--model-repository=/opt/tritonserver/model_repository", \
     "--allow-http=true", \
     "--allow-grpc=true", \
     "--allow-metrics=true", \
     "--log-verbose=0"]
