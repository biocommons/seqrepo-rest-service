"""per-thread globals for seqrepo REST APIs

The server handles requests in a thread pool. A SeqRepo instance holds one
sqlite connection, opened with check_same_thread=False, and sqlite cursors on a
shared connection return mixed or empty rows under concurrent use. Each thread
therefore opens its own SeqRepo instance.
"""

import logging
import threading

from biocommons.seqrepo import SeqRepo
from flask import current_app

_logger = logging.getLogger(__name__)

_thread_local = threading.local()


def get_seqrepo():
    """Return the SeqRepo instance of the current thread, opening it on first use"""
    sr = getattr(_thread_local, "seqrepo", None)
    if sr is None:
        seqrepo_dir = current_app.config["seqrepo_dir"]
        _logger.info(
            "Opening seqrepo_dir=%s in thread %s",
            seqrepo_dir,
            threading.current_thread().name,
        )
        sr = SeqRepo(root_dir=seqrepo_dir)
        _thread_local.seqrepo = sr
    return sr
