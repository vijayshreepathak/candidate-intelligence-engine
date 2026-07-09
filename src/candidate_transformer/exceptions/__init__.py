"""Custom exception hierarchy for the transformation pipeline."""

from __future__ import annotations


class TransformerError(Exception):
    """Base exception for all transformer errors."""

    def __init__(self, message: str, *, recoverable: bool = False) -> None:
        super().__init__(message)
        self.message = message
        self.recoverable = recoverable


class RecoverableError(TransformerError):
    """Error that allows pipeline to continue processing."""

    def __init__(self, message: str) -> None:
        super().__init__(message, recoverable=True)


class FatalError(TransformerError):
    """Error that halts pipeline execution."""

    def __init__(self, message: str) -> None:
        super().__init__(message, recoverable=False)


class ConnectorError(RecoverableError):
    """Error during source connector operation."""

    def __init__(self, message: str, *, connector: str = "", source: str = "") -> None:
        super().__init__(message)
        self.connector = connector
        self.source = source


class NormalizationError(RecoverableError):
    """Error during field normalization."""

    def __init__(self, message: str, *, field: str = "", value: str = "") -> None:
        super().__init__(message)
        self.field = field
        self.value = value


class ProjectionError(RecoverableError):
    """Error during output projection."""

    def __init__(self, message: str, *, path: str = "") -> None:
        super().__init__(message)
        self.path = path


class ValidationError(RecoverableError):
    """Error during schema validation."""

    def __init__(
        self,
        message: str,
        *,
        field: str = "",
        errors: list[str] | None = None,
    ) -> None:
        super().__init__(message)
        self.field = field
        self.errors = errors or []


class IdentityResolutionError(RecoverableError):
    """Error during candidate identity resolution."""

    pass


class MergeError(RecoverableError):
    """Error during field merge operation."""

    def __init__(self, message: str, *, field: str = "") -> None:
        super().__init__(message)
        self.field = field
