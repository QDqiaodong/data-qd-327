import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from demo import EXPECTED, exercise
from retention import Archive


class ArchiveTests(unittest.TestCase):
    def test_retention_and_each_hold_protect_actual_persisted_bytes(self):
        with TemporaryDirectory() as temp:
            self.assertEqual(exercise(Path(temp) / 'archive.db'), EXPECTED)

    def test_deleted_identity_cannot_be_allocated_again(self):
        with TemporaryDirectory() as temp:
            archive = Archive(Path(temp) / 'archive.db')
            archive.store('unique', b'', until=3)
            self.assertEqual(archive.read('unique'), b'')
            archive.delete('unique', 3)
            with self.assertRaises(sqlite3.IntegrityError):
                archive.store('unique', b'new', until=6)
            with self.assertRaises(KeyError):
                archive.hold('unique', 'review')
