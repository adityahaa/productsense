FROM python:3.11-slim
WORKDIR /app
COPY requirements.lock.txt .
RUN pip install --no-cache-dir -r requirements.lock.txt
RUN useradd --uid 10001 --create-home productsense && mkdir /app/runtime && chown productsense /app/runtime
COPY app/*.py ./app/
COPY static/ ./static/
COPY data/demo_feedback.csv data/demo_feedback.json ./data/
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PRODUCTSENSE_DATA_DIR=/app/runtime
USER productsense
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.public_demo:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
