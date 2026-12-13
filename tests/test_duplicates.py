from pathlib import Path
import tempfile
import unittest

from app.duplicates import find_duplicates


class DuplicateTests(unittest.TestCase):
    def test_finds_equal_content_and_never_deletes_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first, second, other = root / "a.txt", root / "b.txt", root / "c.txt"
            first.write_bytes(b"same")
            second.write_bytes(b"same")
            other.write_bytes(b"different")
            groups = find_duplicates([first, second, other])
            self.assertEqual(len(groups), 1)
            self.assertEqual(set(next(iter(groups.values()))), {first, second})
            self.assertTrue(all(path.exists() for path in (first, second, other)))
