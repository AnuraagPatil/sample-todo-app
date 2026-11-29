"""Tests for the sample ToDo command-line application."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import todo


class TodoAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.tasks_file = Path(self.temp_dir.name) / "tasks.json"

    def run_command(self, *argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = todo.main(["--file", str(self.tasks_file), *argv])
        return status, stdout.getvalue(), stderr.getvalue()

    def read_tasks(self):
        return json.loads(self.tasks_file.read_text(encoding="utf-8"))

    def test_add_uses_medium_priority_by_default_and_persists(self):
        status, output, _ = self.run_command("add", "Buy milk")
        self.assertEqual(status, 0)
        self.assertIn("Added task 1: Buy milk (priority: medium)", output)
        self.assertEqual(self.read_tasks(), [{
            "id": 1, "text": "Buy milk", "priority": "medium", "done": False
        }])

    def test_add_accepts_file_option_after_subcommand(self):
        status, _, error = todo.main(["add", "Write tests", "--file", str(self.tasks_file)]), "", ""
        self.assertEqual(status, 0)
        self.assertEqual(self.read_tasks()[0]["text"], "Write tests")

    def test_list_hides_completed_tasks_unless_all_is_set(self):
        todo.save_tasks(self.tasks_file, [
            {"id": 1, "text": "Pending", "priority": "low", "done": False},
            {"id": 2, "text": "Finished", "priority": "high", "done": True},
        ])
        status, output, _ = self.run_command("list")
        self.assertEqual(status, 0)
        self.assertIn("Pending", output)
        self.assertNotIn("Finished", output)
        self.assertIn("1 pending task(s)", output)

        _, all_output, _ = self.run_command("list", "--all")
        self.assertIn("Finished", all_output)
        self.assertIn("x   2.", all_output)

    def test_done_remove_and_clear(self):
        todo.save_tasks(self.tasks_file, [
            {"id": 1, "text": "One", "priority": "medium", "done": False},
            {"id": 2, "text": "Two", "priority": "high", "done": True},
        ])
        status, output, _ = self.run_command("done", "1")
        self.assertEqual(status, 0)
        self.assertIn("Completed task 1", output)
        self.assertTrue(self.read_tasks()[0]["done"])

        status, output, _ = self.run_command("remove", "1")
        self.assertEqual(status, 0)
        self.assertIn("Removed task 1", output)
        self.assertEqual([task["id"] for task in self.read_tasks()], [2])

        status, output, _ = self.run_command("clear")
        self.assertEqual(status, 0)
        self.assertIn("Cleared 1 completed task(s)", output)
        self.assertEqual(self.read_tasks(), [])

    def test_next_id_uses_highest_existing_id(self):
        todo.save_tasks(self.tasks_file, [
            {"id": 2, "text": "Two", "priority": "low", "done": False},
            {"id": 8, "text": "Eight", "priority": "medium", "done": False},
        ])
        self.run_command("add", "Nine")
        self.assertEqual([task["id"] for task in self.read_tasks()], [2, 8, 9])

    def test_corrupt_json_is_not_overwritten(self):
        original = "{not json"
        self.tasks_file.write_text(original, encoding="utf-8")
        status, _, error = self.run_command("add", "Do not erase existing data")
        self.assertEqual(status, 1)
        self.assertIn("not valid JSON", error)
        self.assertEqual(self.tasks_file.read_text(encoding="utf-8"), original)

    def test_invalid_task_records_are_rejected(self):
        self.tasks_file.write_text(json.dumps([
            {"id": 1, "text": "Valid", "priority": "medium", "done": False},
            {"id": 1, "text": "Duplicate", "priority": "low", "done": False},
        ]), encoding="utf-8")
        status, _, error = self.run_command("remove", "1")
        self.assertEqual(status, 1)
        self.assertIn("duplicate task id", error)

    def test_missing_file_is_treated_as_empty(self):
        self.assertEqual(todo.load_tasks(self.tasks_file), [])

    def test_save_creates_parent_directories(self):
        nested_file = Path(self.temp_dir.name) / "nested" / "data" / "tasks.json"
        todo.save_tasks(nested_file, [])
        self.assertEqual(json.loads(nested_file.read_text(encoding="utf-8")), [])


if __name__ == "__main__":
    unittest.main()
