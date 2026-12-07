"""User-facing errors. The CLI prints their message without a traceback."""

from __future__ import annotations


class PipeCutError(Exception):
    """Base class for errors that have a clear, actionable message."""


class ToolNotFoundError(PipeCutError):
    """ffmpeg or ffprobe is missing or cannot be started."""


class MediaError(PipeCutError):
    """The input file cannot be read as a video."""


class StyleError(PipeCutError):
    """The style guide YAML is invalid."""


class MetadataError(PipeCutError):
    """The metadata JSON is invalid."""
