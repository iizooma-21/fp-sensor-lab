# CPU-only image for the FPI API.  Build from the phase1_pipeline folder:
#   docker build -t fpi-api .
#   docker run -p 8000:8000 -e FPI_CORS_ORIGINS=https://your-site.com fpi-api
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir numpy fastapi "uvicorn[standard]" python-multipart pillow
COPY fpi ./fpi
COPY api ./api
COPY fpi_cli.py ./
COPY runs/model_b/stage2_noisy_best.pt runs/model_b/stage3_single_perchan_best.pt ./runs/model_b/
COPY samples ./samples
ENV FPI_THREADS=2
EXPOSE 8000
CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
