# Unified KNELTaxStack engine image: Python engine + connectors +
# prebuilt OTS binaries + vendored OTS templates + offline fixture.
# Built by host docker (build-time only); runs in k3s via kneltaxstack-dev Job.
FROM python:3.12-slim
WORKDIR /app
COPY taxengine/ /app/taxengine/
COPY connect/ /app/connect/
COPY TaxSoftware/ /app/TaxSoftware/
COPY ots/build/ /app/ots/build/
COPY tests/fixtures/ /app/tests/fixtures/
ENV PYTHONPATH=/app
# Default: offline 2024 run (no network, no connector env needed)
CMD ["python", "-m", "taxengine.engine", "2024", "--offline"]
