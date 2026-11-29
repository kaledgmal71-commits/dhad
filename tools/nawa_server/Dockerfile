# خادم نواة: نموذج مفتوح الأوزان (Qwen3-4B-Instruct-2507 بصيغة GGUF) + استرجاع من مكتبة النصوص + تحقق من المنسوب. معالج فقط (Space مجاني).
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir llama-cpp-python==0.3.8 --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
ARG MODEL_REPO=unsloth/Qwen3-4B-Instruct-2507-GGUF
ARG MODEL_FILE=Qwen3-4B-Instruct-2507-Q4_K_M.gguf
RUN mkdir -p /models && curl -fL --retry 5 -o /models/m.gguf https://huggingface.co/${MODEL_REPO}/resolve/main/${MODEL_FILE}
COPY . /app
RUN chown -R user:user /app /models
USER user
ENV HOME=/home/user
EXPOSE 7860
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","7860"]
