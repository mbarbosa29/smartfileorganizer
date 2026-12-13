from pathlib import Path
import tempfile
import unittest

from app.organizer import execute_plan, make_plan, undo_last


class OrganizerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.history = self.root / "history.json"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_preview_does_not_move_and_execution_requires_confirmation(self) -> None:
        source = self.root / "report.PDF"
        source.write_text("content")
        plans = make_plan(self.root, [source])
        self.assertTrue(source.exists())
        self.assertEqual(plans[0].category, "Documentos")
        with self.assertRaises(PermissionError):
            execute_plan(plans, history_path=self.history)
        self.assertTrue(source.exists())

    def test_move_undo_and_conflicting_names_are_safe(self) -> None:
        source = self.root / "report.txt"
        source.write_text("new")
        occupied = self.root / "Documentos" / "report.txt"
        occupied.parent.mkdir()
        occupied.write_text("old")
        plans = make_plan(self.root, [source])
        self.assertEqual(plans[0].destination.name, "report (1).txt")
        self.assertEqual(execute_plan(plans, confirmed=True, history_path=self.history), 1)
        self.assertEqual(occupied.read_text(), "old")
        self.assertTrue(plans[0].destination.exists())
        count, messages = undo_last(self.history)
        self.assertEqual((count, messages), (1, []))
        self.assertTrue(source.exists())

    def test_undo_refuses_to_overwrite_original_location(self) -> None:
        source = self.root / "report.txt"
        source.write_text("new")
        plans = make_plan(self.root, [source])
        execute_plan(plans, confirmed=True, history_path=self.history)
        source.write_text("replacement")
        count, messages = undo_last(self.history)
        self.assertEqual(count, 0)
        self.assertTrue(messages)
        self.assertTrue(plans[0].destination.exists())
