"""
SQLite-anslutningar som stängs när with-blocket är slut.

`with sqlite3.connect(...) as conn:` avslutar bara transaktionen, den stänger
inte anslutningen. sqlite3:s interna cache för SQL-satser pekar dessutom
tillbaka på anslutningen, så den frigörs först när skräpsamlaren gör en full
genomgång. Varje sådan anslutning höll kvar SQLites sidcache (cirka 2 MB), och
webbappen växte med det för varje förfrågan: runt 600 MB efter cache-
uppvärmningen.

Usage:
    from db_connection import connect

    with connect("goldenstat.db") as conn:
        ...
"""
import sqlite3


class ClosingConnection(sqlite3.Connection):
    """En sqlite3-anslutning som stängs när with-blocket lämnas."""

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def connect(database, **kwargs) -> sqlite3.Connection:
    """sqlite3.connect, men anslutningen stängs när with-blocket är slut."""
    kwargs.setdefault("factory", ClosingConnection)
    return sqlite3.connect(database, **kwargs)
