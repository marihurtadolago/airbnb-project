FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home observatory
COPY pipeline pipeline
COPY config config
COPY sql sql
RUN mkdir data warehouse logs && chown observatory data warehouse logs
USER observatory
CMD ["python", "-m", "pipeline.run_daily"]
