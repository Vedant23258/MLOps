"""Custom exceptions for the MLOps batch processing pipeline."""


class PipelineError(Exception):
    """Base exception for pipeline failures."""

    def __init__(self, message: str, version: str = "unknown") -> None:
        super().__init__(message)
        self.message = message
        self.version = version


class ConfigError(PipelineError):
    """Raised when configuration validation or loading fails."""


class DataError(PipelineError):
    """Raised when dataset validation or loading fails."""

    def __init__(self, message: str, version: str = "unknown") -> None:
        super().__init__(message, version=version)


class ProcessingError(PipelineError):
    """Raised when data processing fails."""

    def __init__(self, message: str, version: str = "unknown") -> None:
        super().__init__(message, version=version)
