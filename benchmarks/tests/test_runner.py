import tempfile
import unittest
from pathlib import Path

from benchmarks.run_benchmarks import (
    apply_response,
    apply_patch_response,
    apply_setup_replacements,
    diff_stats,
    parse_file_blocks,
    safe_target,
)


class ResponseParserTests(unittest.TestCase):
    def test_parses_complete_file(self):
        response = "<<<FILE src/example.py>>>\nvalue = 1\n<<<END FILE>>>"
        files, errors = parse_file_blocks(response)
        self.assertEqual(files, {"src/example.py": "value = 1\n"})
        self.assertEqual(errors, [])

    def test_rejects_commentary_outside_blocks(self):
        response = "Here is the fix.\n<<<FILE src/example.py>>>\nvalue = 1\n<<<END FILE>>>"
        _, errors = parse_file_blocks(response)
        self.assertIn("response contained text outside file blocks", errors)

    def test_rejects_unterminated_block(self):
        _, errors = parse_file_blocks("<<<FILE src/example.py>>>\nvalue = 1")
        self.assertIn("unterminated file block for src/example.py", errors)


class EditSafetyTests(unittest.TestCase):
    def test_safe_target_rejects_parent_escape(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ValueError):
                safe_target(Path(temporary), "../outside.py")

    def test_disallowed_file_is_not_written(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            task = {"allowed_files": ["src/allowed.py"], "required_changed_files": []}
            response = "<<<FILE src/blocked.py>>>\nblocked = True\n<<<END FILE>>>"
            changed, errors = apply_response(repo, task, response)
            self.assertEqual(changed, [])
            self.assertIn("disallowed file: src/blocked.py", errors)
            self.assertFalse((repo / "src/blocked.py").exists())

    def test_diff_stats_counts_changed_lines(self):
        stats = diff_stats({"a.py": b"old\n"}, {"a.py": b"new\nextra\n"})
        self.assertEqual(
            stats,
            {"lines_added": 2, "lines_deleted": 1, "binary_files_changed": 0},
        )

    def test_diff_stats_handles_binary_files(self):
        stats = diff_stats({"data.bin": b"\xff"}, {"data.bin": b"\xfe"})
        self.assertEqual(stats["binary_files_changed"], 1)

    def test_setup_replacement_requires_exactly_one_match(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            target = repo / "src/example.py"
            target.parent.mkdir()
            target.write_text("old value\n", encoding="utf-8")
            apply_setup_replacements(
                repo,
                [{"file": "src/example.py", "old": "old", "new": "new"}],
            )
            self.assertEqual(target.read_text(encoding="utf-8"), "new value\n")
            with self.assertRaises(ValueError):
                apply_setup_replacements(
                    repo,
                    [{"file": "src/example.py", "old": "missing", "new": "x"}],
                )

    def test_applies_allowed_unified_patch(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            target = repo / "src/example.py"
            target.parent.mkdir()
            target.write_text("value = 1\n", encoding="utf-8")
            response = """<<<PATCH>>>
diff --git a/src/example.py b/src/example.py
--- a/src/example.py
+++ b/src/example.py
@@ -200 +200 @@
-value = 1
+value = 2
<<<END PATCH>>>"""
            changed, errors = apply_patch_response(
                repo,
                {
                    "allowed_files": ["src/example.py"],
                    "required_changed_files": ["src/example.py"],
                },
                response,
            )
            self.assertEqual(errors, [])
            self.assertEqual(changed, ["src/example.py"])
            self.assertEqual(target.read_text(encoding="utf-8"), "value = 2\n")



if __name__ == "__main__":
    unittest.main()
