# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Domain exceptions for Inkpress.
"""

class InkpressError(Exception):
    """Base exception for all Inkpress domain errors."""
    pass


class EngineError(InkpressError):
    """Raised when an external rendering backend fails."""
    pass


class ValidationError(InkpressError):
    """Raised when input parameters or files are invalid."""
    pass


class StorageError(InkpressError):
    """Raised when download token storage fails."""
    pass
