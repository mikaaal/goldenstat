"""Tests that the web app's database connections are closed after the with block."""
import sqlite3

import pytest

from db_connection import connect


def _is_closed(conn):
    try:
        conn.execute("SELECT 1")
    except sqlite3.ProgrammingError:
        return True
    return False


def test_closed_after_with_block(tmp_path):
    with connect(tmp_path / "x.db") as conn:
        conn.execute("CREATE TABLE t (x)")
        conn.execute("INSERT INTO t VALUES (1)")
    assert _is_closed(conn)
    # The insert was committed before the connection was closed
    with connect(tmp_path / "x.db") as conn:
        assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 1


def test_closed_and_rolled_back_on_error(tmp_path):
    with connect(tmp_path / "x.db") as conn:
        conn.execute("CREATE TABLE t (x)")
    with pytest.raises(RuntimeError):
        with connect(tmp_path / "x.db") as conn:
            conn.execute("INSERT INTO t VALUES (1)")
            raise RuntimeError("boom")
    assert _is_closed(conn)
    with connect(tmp_path / "x.db") as conn:
        assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 0


def test_row_factory_still_works(tmp_path):
    with connect(tmp_path / "x.db") as conn:
        conn.row_factory = sqlite3.Row
        assert conn.execute("SELECT 1 AS one").fetchone()["one"] == 1
