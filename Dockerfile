FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir fastapi uvicorn groq requests python-dotenv ddgs edge-tts pypdf webauthn pywebpush
ENV PYTHONPATH=/app/src PUBLIC=1
RUN useradd -m huni && mkdir data && chown -R huni /app
USER huni
CMD ["sh","-c","uvicorn assistant.web.api:create_app --factory --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
