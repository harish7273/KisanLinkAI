FROM python:3.11-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000

COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

COPY kisan_backend/ ./kisan_backend/
COPY data/ ./data/
COPY admin-web/index.html ./admin-web/index.html
COPY admin-web/404.html ./admin-web/404.html
COPY admin-web/favicon.ico ./admin-web/favicon.ico
COPY admin-web/assets/ ./admin-web/assets/
COPY admin-web/css/ ./admin-web/css/
COPY admin-web/js/ ./admin-web/js/
COPY admin-web/data/ ./admin-web/data/
COPY start_hosted.py .

EXPOSE 8000
CMD ["python", "start_hosted.py"]
