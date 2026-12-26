FROM python:3.12-slim AS runtime

WORKDIR /app

RUN addgroup --system projectmentor && adduser --system --ingroup projectmentor projectmentor

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt

ENV HOME=/home/projectmentor
ENV HF_HOME=/home/projectmentor/.cache/huggingface

COPY . .

RUN mkdir -p "$HF_HOME" && chown -R projectmentor:projectmentor /app /home/projectmentor
USER projectmentor

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]