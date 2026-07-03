"""Configuration loading and parsing."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.exceptions import ConfigError
from app.utils import read_text

REQUIRED_KEYS = ("seed", "window", "version")


def load_config(config_path: Path) -> dict[str, Any]:
    """Load and parse a YAML configuration file.

    Validation of existence, syntax, and required keys is delegated to
    ``validator.validate_config``; this function performs parsing only
    after the file has been confirmed to exist and contain valid YAML.

    Args:
        config_path: Path to the YAML configuration file.

    Returns:
        Parsed configuration dictionary.

    Raises:
        ConfigError: If the file cannot be read or YAML is invalid.
    """
    try:
        raw = read_text(config_path)
    except FileNotFoundError as exc:
        raise ConfigError(
            f"Config file not found: {config_path}",
        ) from exc
    except OSError as exc:
        raise ConfigError(
            f"Unable to read config file: {config_path} ({exc})",
        ) from exc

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

    return parsed


def extract_version(config: dict[str, Any]) -> str:
    """Return the pipeline version string from config.

    Args:
        config: Parsed configuration dictionary.

    Returns:
        Version string, or ``"unknown"`` if absent.
    """
    version = config.get("version")
    if version is None:
        return "unknown"
    return str(version)
