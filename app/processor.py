"""Signal generation from OHLCV close prices."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from app.exceptions import ProcessingError
from app.logger import log_with_fields

# Rolling-mean warm-up strategy (documented):
# pandas rolling(window) uses min_periods=window by default, so the first
# (window - 1) rows produce NaN for rolling_mean. For those rows we assign
# signal = 0 (no trade) rather than extrapolating from partial windows.
# This avoids look-ahead bias and keeps behavior deterministic.


def set_random_seed(seed: int, logger: logging.Logger) -> None:
    """Set the global NumPy random seed for reproducibility.

    Args:
        seed: Integer seed value from configuration.
        logger: Logger for observability.
    """
    np.random.seed(seed)
    log_with_fields(logger, logging.INFO, "Random seed set", seed=seed)


def compute_rolling_mean(close: pd.Series, window: int) -> pd.Series:
    """Compute rolling mean of close prices.

    Args:
        close: Series of close prices.
        window: Rolling window size.

    Returns:
        Series of rolling means (NaN for first window-1 rows).

    Raises:
        ProcessingError: If window exceeds data length.
    """
    if window > len(close):
        raise ProcessingError(
            f"Window size ({window}) exceeds number of rows ({len(close)})",
        )
    return close.rolling(window=window).mean()


def generate_signal(close: pd.Series, rolling_mean: pd.Series) -> pd.Series:
    """Generate binary trading signal from close vs rolling mean.

    Signal is 1 when close > rolling_mean, else 0.
    Rows with NaN rolling_mean (warm-up period) receive signal 0.

    Args:
        close: Series of close prices.
        rolling_mean: Series of rolling means.

    Returns:
        Integer series of signals (0 or 1).
    """
    valid = rolling_mean.notna()
    signal = pd.Series(0, index=close.index, dtype=int)
    signal.loc[valid] = (close.loc[valid] > rolling_mean.loc[valid]).astype(int)
    return signal


def process_dataframe(
    df: pd.DataFrame,
    window: int,
    logger: logging.Logger,
) -> pd.DataFrame:
    """Apply rolling mean and signal generation to the dataframe.

    Args:
        df: Input dataframe with a ``close`` column.
        window: Rolling window size from config.
        logger: Logger for observability.

    Returns:
        Dataframe with added ``rolling_mean`` and ``signal`` columns.

    Raises:
        ProcessingError: If processing fails.
    """
    try:
        close = df["close"].astype(float)
    except (KeyError, ValueError, TypeError) as exc:
        raise ProcessingError(f"Invalid close column: {exc}") from exc

    log_with_fields(
        logger,
        logging.INFO,
        "Computing rolling mean",
        window=window,
        rows=len(df),
    )
    rolling_mean = compute_rolling_mean(close, window)

    log_with_fields(logger, logging.INFO, "Generating signal")
    signal = generate_signal(close, rolling_mean)

    result = df.copy()
    result["rolling_mean"] = rolling_mean
    result["signal"] = signal
    return result
