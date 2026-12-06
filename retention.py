"""Preserve archive bytes until retention and all independent holds permit deletion."""
import sqlite3
from contextlib import closing, contextmanager


class DeletionBlocked(ValueError):
    pass


def _tick(value):
    if type(value) is not int or not 0 <= value < 2**63:
        raise ValueError('expected a nonnegative int64 tick')


class Archive:
    def __init__(self, path):
        self.path = path
        with self._db(write=True) as db:
            db.execute('CREATE TABLE IF NOT EXISTS objects (id TEXT PRIMARY KEY, until_tick INTEGER NOT NULL, body BLOB)')
            db.execute('CREATE TABLE IF NOT EXISTS holds (object TEXT REFERENCES objects(id), reason TEXT, '
                       'PRIMARY KEY(object,reason))')

    @contextmanager
    def _db(self, *, write=False):
        with closing(sqlite3.connect(self.path, timeout=3)) as db, db:
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            yield db

    def store(self, name, data, until):
        _tick(until)
        if not isinstance(name, str) or not name or not isinstance(data, bytes) or len(data) > 1024**2:
            raise ValueError('expected a name and at most 1 MiB of bytes')
        with self._db(write=True) as db:
            db.execute('INSERT INTO objects VALUES (?,?,?)', (name, until, data))

    @staticmethod
    def _object(db, name):
        row = db.execute('SELECT until_tick,body FROM objects WHERE id=?', (name,)).fetchone()
        if row is None or row[1] is None:
            raise KeyError(name)
        return row

    def read(self, name):
        with self._db() as db:
            return self._object(db, name)[1]

    def hold(self, name, reason):
        if not isinstance(reason, str) or not reason:
            raise ValueError('a hold requires an identity')
        with self._db(write=True) as db:
            self._object(db, name)
            db.execute('INSERT OR IGNORE INTO holds VALUES (?,?)', (name, reason))

    def release(self, name, reason):
        with self._db(write=True) as db:
            return bool(db.execute('DELETE FROM holds WHERE object=? AND reason=?', (name, reason)).rowcount)

    def delete(self, name, now):
        _tick(now)
        with self._db(write=True) as db:
            until, _ = self._object(db, name)
            if now < until:
                raise DeletionBlocked('retention period is active')
            if db.execute('SELECT 1 FROM holds WHERE object=? LIMIT 1', (name,)).fetchone():
                raise DeletionBlocked('one or more holds are active')
            db.execute('UPDATE objects SET body=NULL WHERE id=?', (name,))
