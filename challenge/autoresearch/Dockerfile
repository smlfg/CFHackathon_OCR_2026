# Variant worker image: Tesseract + scorer deps + OpenCode.
# Contains tools only. Repo, data and credentials are mounted at run time
# (see compose.yaml); nothing secret is baked in.
FROM python:3.12-slim

ARG OPENCODE_VERSION=1.19.3

RUN apt-get update && apt-get install -y --no-install-recommends \
        tesseract-ocr tesseract-ocr-eng tesseract-ocr-deu \
        fonts-dejavu-core git ca-certificates curl nodejs npm \
    && rm -rf /var/lib/apt/lists/*

# Scorer deps (requirements.txt of the repo) + Tesseract wrapper.
RUN pip install --no-cache-dir pytesseract pillow numpy apted lxml

RUN npm install -g opencode-ai@${OPENCODE_VERSION} && npm cache clean --force

# Comparable timing between parallel containers: one OpenMP thread each.
ENV OMP_THREAD_LIMIT=1 \
    OPENCODE_DISABLE_AUTOUPDATE=1 \
    HOME=/home/agent

RUN useradd -m -d /home/agent agent \
    && mkdir -p /work /shared /home/agent/.local/share/opencode /home/agent/.config/opencode \
    && chown -R agent /work /home/agent
USER agent
WORKDIR /work
CMD ["sleep", "infinity"]
