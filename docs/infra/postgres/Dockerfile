FROM timescale/timescaledb-ha:pg15

USER root
RUN apt-get update             && apt-get install -y --no-install-recommends postgresql-15-pgvector             && rm -rf /var/lib/apt/lists/*
USER postgres
