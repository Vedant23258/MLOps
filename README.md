# MLOps Batch Processing Pipeline

A minimal, production-grade MLOps-style batch processing pipeline for quantitative trading signal generation. This project demonstrates reproducibility, observability, deployment readiness, and production engineering practices.

## Overview

This pipeline ingests OHLCV market data, computes a rolling mean on the **close** price, and generates a binary trading signal:

- **Signal = 1** when `close > rolling_mean`
- **Signal = 0** otherwise

The pipeline validates all inputs, emits structured JSON metrics, writes timestamped logs, and exits with appropriate status codes — suitable for containerized batch jobs in a trading infrastructure.

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌─────────────┐
│  CLI Entry  │────▶│  Validator   │────▶│  Processor  │────▶│   Metrics   │
│   run.py    │     │ config + CSV │     │ rolling avg │     │  JSON out   │
└─────────────┘     └──────────────┘     └─────────────┘     └─────────────┘
       │                   │                    │                    │
       └───────────────────┴────────────────────┴────────────────────┘
                                    │
                           Structured JSON Logging
                              (run.log)
```

### Processing Flow

1. Parse CLI arguments (no hardcoded paths)
2. Validate config file (existence, YAML syntax, required keys)
3. Validate dataset (existence, readability, non-empty, `close` column)
4. Set NumPy random seed for reproducibility
5. Compute rolling mean with configurable window
6. Generate binary signal
7. Write metrics JSON and structured logs
8. Print metrics to stdout; exit 0 (success) or 1 (failure)

### Rolling Mean Warm-Up Strategy

`pandas.Series.rolling(window)` uses `min_periods=window` by default. The first **(window − 1)** rows produce `NaN` for the rolling mean. For those rows, **signal = 0** (no trade). This avoids look-ahead bias from partial windows and keeps behavior deterministic.

## Folder Structure

```
mlops_task/
├── app/
│   ├── __init__.py
│   ├── config_loader.py   # YAML config parsing
│   ├── validator.py       # Config and dataset validation
│   ├── processor.py       # Rolling mean and signal generation
│   ├── metrics.py         # Metrics building and persistence
│   ├── logger.py          # Structured JSON logging
│   ├── exceptions.py      # Custom exception hierarchy
│   └── utils.py           # Shared utilities
├── run.py                 # CLI entry point
├── config.yaml            # Pipeline configuration
├── data.csv               # Sample OHLCV dataset (10,000 rows)
├── Dockerfile             # Container definition
├── requirements.txt       # Python dependencies
├── README.md
├── .gitignore
└── LICENSE
```

## Installation

### Prerequisites

- Python 3.12 (local development)
- Python 3.9+ (Docker uses `python:3.9-slim`)

### Virtual Environment

```bash
cd mlops_task
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## CLI Usage

```bash
python run.py \
  --input data.csv \
  --config config.yaml \
  --output metrics.json \
  --log-file run.log
```

All paths are supplied via CLI arguments — nothing is hardcoded.

### Example Success Output

```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4990,
  "latency_ms": 127,
  "seed": 42,
  "status": "success"
}
```

### Example Error Output

```json
{
  "version": "v1",
  "status": "error",
  "error_message": "Dataset missing required column 'close'. Found: open, high, low, volume"
}
```

Metrics JSON is **always written**, even on failure.

## Docker

### Build

```bash
docker build -t mlops-task .
```

### Run

```bash
docker run --rm mlops-task
```

The container:

- Includes `config.yaml` and sample `data.csv`
- Generates `metrics.json` and `run.log` inside the container
- Prints `metrics.json` to stdout
- Exits with code **0** on success, **non-zero** on failure

To persist outputs locally:

```bash
docker run --rm -v "%cd%:/app/output" mlops-task \
  python run.py --input data.csv --config config.yaml \
  --output /app/output/metrics.json --log-file /app/output/run.log
```

## Logging

Logs are written in **structured JSON** format (production bonus feature), enabling ingestion by ELK, Datadog, CloudWatch, or similar observability platforms.

Each log entry includes:

| Field       | Description                    |
|-------------|--------------------------------|
| `timestamp` | UTC ISO-8601 timestamp         |
| `level`     | Log level (INFO, ERROR, etc.)  |
| `logger`    | Logger name                    |
| `message`   | Human-readable message         |
| `*`         | Additional structured fields   |

Logged events: job start, CLI args, config, rows loaded, rolling mean, signal generation, metrics, errors, exceptions, finish status, execution time.

Example log line:

```json
{"timestamp": "2026-07-03T14:20:01.123456+00:00", "level": "INFO", "logger": "mlops_task", "message": "Rows loaded", "rows": 10000}
```

## Validation

| Check                    | Error Type   |
|--------------------------|--------------|
| Config file exists       | ConfigError  |
| Valid YAML syntax        | ConfigError  |
| Required keys present    | ConfigError  |
| `seed` is integer        | ConfigError  |
| `window` is positive int | ConfigError  |
| `version` is non-empty   | ConfigError  |
| Dataset file exists      | DataError    |
| CSV readable             | DataError    |
| Dataset not empty        | DataError    |
| `close` column exists    | DataError    |

All errors return meaningful messages in both logs and metrics JSON.

## Configuration

`config.yaml`:

```yaml
seed: 42
window: 5
version: "v1"
```

| Key       | Type   | Description                          |
|-----------|--------|--------------------------------------|
| `seed`    | int    | NumPy random seed for reproducibility|
| `window`  | int    | Rolling window size for mean         |
| `version` | string | Pipeline version tracked in metrics  |

## Future Improvements

- **Orchestration**: Airflow / Prefect DAG for scheduled batch runs
- **Data versioning**: DVC or lakeFS for dataset lineage
- **Model registry**: MLflow for experiment tracking and artifact storage
- **Retry mechanism**: Exponential backoff for transient I/O failures
- **Health checks**: Liveness/readiness probes for Kubernetes deployment
- **Unit & integration tests**: pytest suite with CI via GitHub Actions
- **Config schema**: JSON Schema or Pydantic validation for stricter typing
- **Metrics export**: Prometheus pushgateway or OpenTelemetry integration

## License

MIT — see [LICENSE](LICENSE).

## Repository Metadata

**Description:** Minimal MLOps batch pipeline for OHLCV signal generation with structured logging, Docker support, and production-grade validation.

**Topics:** `mlops`, `python`, `batch-processing`, `quantitative-trading`, `docker`, `structured-logging`, `observability`, `data-pipeline`

### Suggested Commit History

```
feat: initialize project structure and dependencies
feat: add config and dataset validation modules
feat: implement rolling mean signal processor
feat: add structured JSON logging and metrics output
feat: add CLI entry point with graceful error handling
feat: add Dockerfile and containerized execution
docs: add README with architecture and usage guide
chore: add MIT license and .gitignore
```
