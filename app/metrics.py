"""Metrics collection and serialization."""

from __future__ import annotations

import time
from typing import Any

import pandas as pd

from app.utils import write_json


class MetricsTimer:
    """Context manager for measuring pipeline latency in milliseconds."""

    def __init__(self) -> None:
        self._start: float = 0.0
        self.latency_ms: int = 0

    def __enter__(self) -> MetricsTimer:
        self._start = time.perf_counter()
        return self

    def __exit__(self, *args: object) -> None:
        elapsed = time.perf_counter() - self._start
        self.latency_ms = int(round(elapsed * 1000))


def compute_signal_rate(signals: pd.Series) -> float:
    """Calculate the fraction of rows with signal == 1.

    Args:
        signals: Series of binary signals.

    Returns:
        Signal rate rounded to four decimal places.
    """
    if len(signals) == 0:
        return 0.0
    rate = signals.sum() / len(signals)
    return round(float(rate), 4)


def build_success_metrics(
    version: str,
    rows_processed: int,
    signal_rate: float,
    latency_ms: int,
    seed: int,
) -> dict[str, Any]:
    """Build the success metrics payload.

    Args:
        version: Pipeline version string.
        rows_processed: Number of rows processed.
        signal_rate: Fraction of positive signals.
        latency_ms: Execution latency in milliseconds.
        seed: Random seed used.

    Returns:
        Metrics dictionary matching the required schema.
    """
    return {
        "version": version,
        "rows_processed": rows_processed,
        "metric": "signal_rate",
        "value": signal_rate,
        "latency_ms": latency_ms,
        "seed": seed,
        "status": "success",
    }


def build_error_metrics(version: str, error_message: str) -> dict[str, Any]:
    """Build the error metrics payload.

    Args:
        version: Pipeline version string (or ``"unknown"``).
        error_message: Human-readable error description.

    Returns:
        Metrics dictionary matching the required error schema.
    """
    return {
        "version": version,
        "status": "error",
        "error_message": error_message,
    }


def write_metrics(output_path: str | Any, payload: dict[str, Any]) -> None:
    """Persist metrics JSON to disk.

    Args:
        output_path: Destination path (Path or str).
        payload: Metrics dictionary.
    """
    from pathlib import Path

    write_json(Path(output_path), payload)
