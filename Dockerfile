FROM python:3.12-slim
WORKDIR /srv
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install --no-cache-dir fastapi uvicorn pydantic
COPY backend backend
COPY frontend frontend
WORKDIR /srv/backend
ENV DATABASE_PATH=/srv/backend/data/retainops.db \
    MODEL_PATH=/srv/backend/model/churn_model.pth \
    AUTO_SEED=true
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
