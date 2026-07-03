#!/usr/bin/env python3
"""CLI entry point for the MLOps batch processing pipeline."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from app.exceptions import ConfigError, DataError, PipelineError, ProcessingError
from app.logger import log_with_fields, setup_logger
from app.metrics import (
    MetricsTimer,
    build_error_metrics,
    build_success_metrics,
    compute_signal_rate,
    write_metrics,
)
from app.processor import process_dataframe, set_random_seed
from app.utils import resolve_path
from app.validator import load_and_validate_data, validate_config_file


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv: Optional argument list (defaults to sys.argv).

    Returns:
        Parsed namespace with input, config, output, and log_file paths.
    """
    parser = argparse.ArgumentParser(
        description="MLOps batch processing pipeline for OHLCV signal generation",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to OHLCV CSV dataset",
    )
    parser.add_argument(
        "--config",
        required=True,
        help="Path to YAML configuration file",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to write metrics JSON",
    )
    parser.add_argument(
        "--log-file",
        required=True,
        help="Path to write structured log output",
    )
    return parser.parse_args(argv)


def run_pipeline(
    input_path: Path,
    config_path: Path,
    output_path: Path,
    log_file: Path,
) -> dict:
    """Execute the full batch pipeline.

    Args:
        input_path: Path to CSV dataset.
        config_path: Path to YAML config.
        output_path: Path for metrics JSON output.
        log_file: Path for log file output.

    Returns:
        Success metrics dictionary.

    Raises:
        PipelineError: On validation or processing failure.
    """
    logger = setup_logger("mlops_task", log_file=log_file)
    version = "unknown"

    log_with_fields(logger, logging.INFO, "Job start")
    log_with_fields(
        logger,
        logging.INFO,
        "CLI arguments",
        input=str(input_path),
        config=str(config_path),
        output=str(output_path),
        log_file=str(log_file),
    )

    with MetricsTimer() as timer:
        config = validate_config_file(config_path)
        version = str(config["version"])
        log_with_fields(logger, logging.INFO, "Config loaded", config=config)

        seed = int(config["seed"])
        window = int(config["window"])
        set_random_seed(seed, logger)

        try:
            df = load_and_validate_data(input_path)
        except DataError as exc:
            raise DataError(exc.message, version=version) from exc
        log_with_fields(
            logger,
            logging.INFO,
            "Rows loaded",
            rows=len(df),
        )

        result = process_dataframe(df, window, logger)
        signal_rate = compute_signal_rate(result["signal"])
        rows_processed = len(result)

    metrics = build_success_metrics(
        version=version,
        rows_processed=rows_processed,
        signal_rate=signal_rate,
        latency_ms=timer.latency_ms,
        seed=seed,
    )

    log_with_fields(logger, logging.INFO, "Metrics generated", metrics=metrics)
    log_with_fields(
        logger,
        logging.INFO,
        "Job finished",
        status="success",
        execution_time_ms=timer.latency_ms,
    )
    return metrics


def main(argv: list[str] | None = None) -> int:
    """Run the pipeline and handle errors gracefully.

    Args:
        argv: Optional argument list.

    Returns:
        Exit code: 0 on success, 1 on failure.
    """
    args = parse_args(argv)
    input_path = resolve_path(args.input)
    config_path = resolve_path(args.config)
    output_path = resolve_path(args.output)
    log_file = resolve_path(args.log_file)

    version = "unknown"
    logger = setup_logger("mlops_task", log_file=log_file)

    try:
        metrics = run_pipeline(input_path, config_path, output_path, log_file)
        write_metrics(output_path, metrics)
        print(json.dumps(metrics, indent=2))
        return 0

    except (ConfigError, DataError, ProcessingError, PipelineError) as exc:
        version = getattr(exc, "version", "unknown")
        error_message = exc.message if hasattr(exc, "message") else str(exc)
        log_with_fields(
            logger,
            logging.ERROR,
            "Pipeline error",
            error=error_message,
            version=version,
        )
        metrics = build_error_metrics(version, error_message)
        write_metrics(output_path, metrics)
        print(json.dumps(metrics, indent=2))
        log_with_fields(
            logger,
            logging.ERROR,
            "Job finished",
            status="error",
        )
        return 1

    except Exception as exc:
        error_message = f"Unexpected error: {exc}"
        log_with_fields(
            logger,
            logging.ERROR,
            error_message,
            exc_info=True,
        )
        metrics = build_error_metrics(version, error_message)
        write_metrics(output_path, metrics)
        print(json.dumps(metrics, indent=2))
        log_with_fields(
            logger,
            logging.ERROR,
            "Job finished",
            status="error",
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
