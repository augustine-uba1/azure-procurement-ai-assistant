FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app

ENV POLICY_MCP_HOST=0.0.0.0
EXPOSE 8000
USER 10001
CMD ["python", "-m", "app.main"]
