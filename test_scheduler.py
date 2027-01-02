import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


from unittest.mock import patch


class Scheduler(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(
            patch.dict(os.environ, CRONJOB_DIR=root, CRONJOB_AGENTS="agent-qa")
        )
        self.enterContext(patch.dict(sys.modules))
        sys.modules.pop("cronjob_manager", None)
        import cronjob_manager as cm

        self.cm = cm
        self.assertEqual(cm.BASE_DIR, Path(root))
        self.task = cm.add_task("first", "agent-qa", "check")["task_id"]

    def test_dispatch(self):
        executable = self.cm.BASE_DIR / "hermes"
        executable.write_text(
            "#!/bin/sh\n"
            'test "$#" = 4 && test "$1" = chat && test "$2" = --oneshot && '
            'test "$3" = -q || exit 2\n'
            'printf "%s" "$4"\n'
        )
        executable.chmod(0o700)
        os.environ["PATH"] = str(self.cm.BASE_DIR)
        self.assertTrue(self.cm.update_task(self.task, body="--help; $HOME"))
        result = self.cm.run_scheduler()
        self.assertTrue(result["success"], result)
        self.assertIn("agent-qa", result["output"])
        self.assertIn("--help; $HOME", result["output"])
        self.assertEqual(self.cm.list_tasks(), [])

    def test_single_claim_and_manual_recovery(self):
        from concurrent.futures import ThreadPoolExecutor

        cm = self.cm
        ids = [self.task] + [
            cm.add_task(str(i), "agent-qa", "check")["task_id"] for i in range(9)
        ]
        with ThreadPoolExecutor(10) as pool:
            self.assertEqual(sum(pool.map(cm.mark_running, ids)), 1)
        (running,) = cm.list_tasks("running")
        self.assertTrue(cm.mark_failed(running["id"], "confirmed interrupted"))
        self.assertTrue(cm.mark_running(cm.get_next_task()["id"]))

    def test_completion_write_fails(self):
        cm = self.cm
        save = cm.save_tasks

        def fail_completion(data):
            return save(data) if data["tasks"] else False

        with patch(
            "subprocess.run", return_value=subprocess.CompletedProcess([], 0)
        ) as launch:
            with patch.object(cm, "save_tasks", side_effect=fail_completion):
                result = cm.run_scheduler()
            self.assertFalse(result["success"])
            self.assertIn("persist", result["error"])
            self.assertEqual(cm.list_tasks("running")[0]["id"], self.task)
            cm.run_scheduler()
            launch.assert_called_once()

    def test_cooldown_after_removal(self):
        from datetime import timedelta

        self.assertTrue(self.cm.mark_completed(self.task))
        self.assertEqual(self.cm.list_tasks(), [])
        self.assertFalse(self.cm.add_task("first", "agent-qa", "check")["success"])
        record = self.cm.load_tasks()["history"]["recent"][0]
        end = self.cm.datetime.fromisoformat(record["completed_at"]) + timedelta(
            hours=1
        )
        with patch.object(self.cm, "datetime", wraps=self.cm.datetime) as clock:
            clock.now.return_value = end - timedelta(microseconds=1)
            self.assertFalse(self.cm.add_task("first", "agent-qa", "check")["success"])
            clock.now.return_value = end
            self.assertTrue(self.cm.add_task("first", "agent-qa", "check")["success"])

    def test_update_log(self):
        with self.assertLogs(self.cm.logger) as logs:
            self.assertTrue(self.cm.update_task(self.task, body="redact"))
        self.assertIn(self.task, logs.output[0])
        self.assertIn("body", logs.output[0])
        self.assertNotIn("redact", str(logs.output))

    def test_live_roles(self):
        os.environ["CRONJOB_AGENTS"] = "new"
        self.assertFalse(self.cm.add_task("second", "agent-qa", "check")["success"])
        self.assertTrue(self.cm.add_task("second", "new", "check")["success"])
        self.assertEqual(self.cm.get_queue_status()["by_agent"], {"new": 1})

    def test_flags_do_not_dispatch(self):
        before = self.cm.TASKS_FILE.read_bytes()
        os.environ["PATH"] = str(self.cm.BASE_DIR)
        for flag, code in [("--help", 0), ("--unknown", 2)]:
            result = subprocess.run(
                [sys.executable, self.cm.__file__, flag], capture_output=True
            )
            self.assertEqual(result.returncode, code)
            self.assertEqual(self.cm.TASKS_FILE.read_bytes(), before)

    def test_missing_executable(self):
        os.environ["PATH"] = str(self.cm.BASE_DIR)
        self.assertFalse(self.cm.run_scheduler()["success"])
        self.assertEqual(self.cm.get_next_task()["id"], self.task)

    def test_read_failure(self):
        queue = self.cm.TASKS_FILE
        before = queue.read_bytes()
        with patch("json.load", side_effect=OSError("read failed")):
            with self.assertRaises(OSError):
                self.cm.add_task("second", "agent-qa", "check")
        self.assertEqual(queue.read_bytes(), before)
        for content in (b"{", b"{}", b"\xff"):
            queue.write_bytes(content)
            with self.assertRaises(ValueError):
                self.cm.add_task("second", "agent-qa", "check")
            self.assertEqual(queue.read_bytes(), content)


class Isolation(unittest.TestCase):
    def test_suite_preserves_queue(self):
        with tempfile.TemporaryDirectory() as root:
            queue = Path(root, "tasks.json")
            queue.write_text('{"tasks": [{"id": "keep"}]}')
            before = queue.read_bytes()
            result = subprocess.run(
                [sys.executable, "test_cronjob_manager.py"],
                cwd=Path(__file__).parent,
                capture_output=True,
                env=dict(os.environ, CRONJOB_DIR=root),
            )
            self.assertEqual(result.returncode, 0, result.stderr[-500:])
            self.assertEqual(queue.read_bytes(), before)
            self.assertEqual(list(Path(root).iterdir()), [queue])
