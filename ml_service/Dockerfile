FROM python:3.11-slim
WORKDIR /app

COPY ml_pipeline/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ml_pipeline/src/ ./src/
COPY ml_service/app.py .

ENV PYTHONPATH=/app/src

EXPOSE 5001
CMD ["python", "app.py"]
