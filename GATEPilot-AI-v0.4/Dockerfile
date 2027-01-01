# Optional single-container development configuration. Build not tested here.
FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
 && useradd --system --uid 10001 --create-home gatepilot
COPY backend/app /app/backend/app
COPY frontend/local /app/frontend/local
RUN mkdir -p /app/data && chown -R gatepilot:gatepilot /app/data
ENV AI_PROVIDER=offline ENABLE_SCHEDULER=0 DATABASE_URL=sqlite:////app/data/gatepilot.db
USER gatepilot
WORKDIR /app/backend
EXPOSE 8000
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
