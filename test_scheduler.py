import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Isolation(unittest.TestCase):
    def test_suite_preserves_queue(self):
        with tempfile.TemporaryDirectory() as root:
            queue = Path(root, 'tasks.json')
            queue.write_text('{"tasks": [{"id": "keep"}]}')
            before = queue.read_bytes()
            result = subprocess.run(
                [sys.executable, 'test_cronjob_manager.py'],
                cwd=Path(__file__).parent, capture_output=True,
                env=dict(os.environ, CRONJOB_DIR=root),
            )
            self.assertEqual(result.returncode, 0, result.stderr[-500:])
            self.assertEqual(queue.read_bytes(), before)
            self.assertEqual(list(Path(root).iterdir()), [queue])
