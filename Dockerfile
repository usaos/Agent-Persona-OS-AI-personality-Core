FROM python:3.10-slim

WORKDIR /app

COPY pyproject.toml .
COPY src ./src

RUN pip install --no-cache-dir -e .

EXPOSE 8765

VOLUME ["/app/persona_data"]

CMD ["persona", "web", "--host", "0.0.0.0", "--port", "8765", "--no-open-browser"]
