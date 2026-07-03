"""Input validation for configuration and dataset files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from app.config_loader import REQUIRED_KEYS, extract_version
from app.exceptions import ConfigError, DataError
from app.utils import read_text


def validate_config_path(config_path: Path) -> None:
    """Verify that the configuration file exists.

    Args:
        config_path: Path to the configuration file.

    Raises:
        ConfigError: If the file does not exist or is not a file.
    """
    if not config_path.exists():
        raise ConfigError(f"Config file not found: {config_path}")
    if not config_path.is_file():
        raise ConfigError(f"Config path is not a file: {config_path}")


def validate_config_content(config: dict[str, Any]) -> None:
    """Validate required keys and value types in a parsed config.

    Args:
        config: Parsed configuration dictionary.

    Raises:
        ConfigError: If required keys are missing or values are invalid.
    """
    missing = [key for key in REQUIRED_KEYS if key not in config]
    if missing:
        raise ConfigError(
            f"Config missing required keys: {', '.join(missing)}",
            version=extract_version(config),
        )

    seed = config["seed"]
    if not isinstance(seed, int):
        raise ConfigError(
            f"Config key 'seed' must be an integer, got {type(seed).__name__}",
            version=extract_version(config),
        )

    window = config["window"]
    if not isinstance(window, int) or window < 1:
        raise ConfigError(
            "Config key 'window' must be a positive integer",
            version=extract_version(config),
        )

    version = config["version"]
    if not isinstance(version, str) or not version.strip():
        raise ConfigError(
            "Config key 'version' must be a non-empty string",
            version=extract_version(config),
        )


def validate_config_file(config_path: Path) -> dict[str, Any]:
    """Validate config existence, YAML syntax, and required keys.

    Args:
        config_path: Path to the configuration file.

    Returns:
        Parsed and validated configuration dictionary.

    Raises:
        ConfigError: On any validation failure.
    """
    validate_config_path(config_path)

    try:
        raw = read_text(config_path)
    except OSError as exc:
        raise ConfigError(f"Unable to read config file: {exc}") from exc

    try:
        parsed = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise ConfigError(f"Invalid YAML syntax in config: {exc}") from exc

    if parsed is None:
        raise ConfigError("Config file is empty")

    if not isinstance(parsed, dict):
        raise ConfigError(
            f"Config must be a YAML mapping, got {type(parsed).__name__}",
        )

    validate_config_content(parsed)
    return parsed


def validate_data_path(data_path: Path) -> None:
    """Verify that the dataset file exists.

    Args:
        data_path: Path to the CSV dataset.

    Raises:
        DataError: If the file does not exist or is not a file.
    """
    if not data_path.exists():
        raise DataError(f"Dataset file not found: {data_path}")
    if not data_path.is_file():
        raise DataError(f"Dataset path is not a file: {data_path}")


def validate_dataframe(df: pd.DataFrame) -> None:
    """Validate that the dataframe is non-empty and contains ``close``.

    Args:
        df: Loaded dataframe.

    Raises:
        DataError: If validation fails.
    """
    if df.empty:
        raise DataError("Dataset is empty")

    if "close" not in df.columns:
        available = ", ".join(str(col) for col in df.columns)
        raise DataError(
            f"Dataset missing required column 'close'. Found: {available}",
        )


def load_and_validate_data(data_path: Path) -> pd.DataFrame:
    """Load CSV data and validate structure.

    Args:
        data_path: Path to the OHLCV CSV file.

    Returns:
        Validated dataframe.

    Raises:
        DataError: On any validation or read failure.
    """
    validate_data_path(data_path)

    try:
        df = pd.read_csv(data_path)
    except pd.errors.EmptyDataError as exc:
        raise DataError("Dataset file is empty or unreadable") from exc
    except pd.errors.ParserError as exc:
        raise DataError(f"Unable to parse CSV: {exc}") from exc
    except OSError as exc:
        raise DataError(f"Unable to read dataset: {exc}") from exc

    validate_dataframe(df)
    return df
