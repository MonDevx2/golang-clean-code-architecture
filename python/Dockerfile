FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir .
USER nobody
EXPOSE 3000
CMD ["sh", "-c", "python -m src.infrastructure.database.postgres.migration && python -m src.infrastructure.fastapi.main"]
