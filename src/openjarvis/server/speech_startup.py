"""Background speech-to-text discovery for the API server."""

from __future__ import annotations

import logging
import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import FastAPI

    from openjarvis.core.config import JarvisConfig

logger = logging.getLogger(__name__)


def start_speech_discovery(app: FastAPI, config: JarvisConfig) -> threading.Thread:
    """Discover the speech backend without blocking server startup.

    A backend's health check can download a model (Faster-Whisper does), which
    may take minutes or stall on a restricted network. ``app.state`` reports
    ``speech_backend_loading`` until the backend is published or discovery
    fails. The thread is a daemon so a stalled download cannot block shutdown.
    """

    def _discover() -> None:
        try:
            from openjarvis.speech._discovery import get_speech_backend

            backend = get_speech_backend(config)
            app.state.speech_backend = backend
            if backend is not None:
                logger.info("Speech backend ready: %s", backend.backend_id)
        except Exception as exc:
            logger.warning("Speech backend discovery failed: %s", exc)
        finally:
            app.state.speech_backend_loading = False

    app.state.speech_backend_loading = True
    thread = threading.Thread(target=_discover, name="speech-discovery", daemon=True)
    thread.start()
    return thread


__all__ = ["start_speech_discovery"]
