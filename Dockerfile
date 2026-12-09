FROM python:3.11-slim
WORKDIR /bench
ENV PYTHONDONTWRITEBYTECODE=1
COPY . .
ENTRYPOINT ["python3", "-m", "beadrail"]
