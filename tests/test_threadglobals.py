"""Tests of the per-thread SeqRepo instances that the API routes use"""

import pathlib
import threading
from concurrent.futures import ThreadPoolExecutor

from seqrepo_rest_service.cli import create_app
from seqrepo_rest_service.threadglobals import get_seqrepo

SEQREPO_DIR = pathlib.Path(__file__).parent / "data" / "seqrepo" / "master"
SEQ_ID = "IIXILYBQCpHdC4qpI3sOQ_HAeAm9bmeF"  # phiX174 (seqrepo internal id)


def _get_seqrepo_in_app_context(flask_app):
    with flask_app.app_context():
        return get_seqrepo()


def test_get_seqrepo_returns_same_instance_within_thread():
    flask_app = create_app(SEQREPO_DIR).app
    assert _get_seqrepo_in_app_context(flask_app) is _get_seqrepo_in_app_context(flask_app)


def test_get_seqrepo_returns_distinct_instance_per_thread():
    flask_app = create_app(SEQREPO_DIR).app
    barrier = threading.Barrier(4)

    def job(_):
        sr = _get_seqrepo_in_app_context(flask_app)
        barrier.wait()  # keep all four threads alive at the same time
        return id(sr)

    with ThreadPoolExecutor(4) as executor:
        ids = set(executor.map(job, range(4)))
    assert len(ids) == 4


def test_get_seqrepo_concurrent_alias_lookups():
    """Concurrent alias lookups must not share one sqlite connection.

    A SeqRepo shared between threads returns empty results and raises
    sqlite3.InterfaceError or IndexError under concurrent lookups.
    """
    flask_app = create_app(SEQREPO_DIR).app

    def job(_):
        sr = _get_seqrepo_in_app_context(flask_app)
        return len(list(sr.aliases.find_aliases(seq_id=SEQ_ID)))

    with ThreadPoolExecutor(16) as executor:
        counts = list(executor.map(job, range(4000)))
    assert set(counts) == {counts[0]}
    assert counts[0] > 0
