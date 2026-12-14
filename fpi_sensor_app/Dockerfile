# Optional: run the app in Docker instead of run.sh / run.bat.
#   docker build -t fpi-sensor .
#   docker run -p 8000:8000 fpi-sensor            then open http://localhost:8000
FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r backend/requirements.txt
COPY backend backend
COPY frontend frontend
COPY samples samples
ENV FPI_THREADS=2
WORKDIR /app/backend
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
