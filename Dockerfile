# Recipe for packing the BackToU backend.
FROM python:3.13-slim

# Print logs straight away, and don't write .pyc files.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Install packages first. Docker reuses this step until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini .
COPY alembic ./alembic
COPY app ./app

# Run as a normal user instead of root.
RUN useradd --system --no-create-home appuser
USER appuser

EXPOSE 8000

# Keep one worker. Chat keeps its open connections in memory, so a second
# worker would split people in the same chat apart.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
