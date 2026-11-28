FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir requests pytest
COPY connect ./connect
COPY taxengine ./taxengine
COPY tests ./tests
ENV PYTHONUNBUFFERED=1
CMD ["python", "-m", "pytest", "-q", "tests"]
