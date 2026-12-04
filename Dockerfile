FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir . && useradd --create-home council
USER council
WORKDIR /home/council
ENTRYPOINT ["code-council"]
CMD ["--help"]
