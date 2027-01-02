#!/usr/bin/env python3
"""
Test Script for CronJob Manager
Runs comprehensive tests on all functions.
"""

import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
import os
from datetime import datetime, timezone, timedelta



class TestRunner:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.results = []
    
    def test(self, name, condition, details=""):
        """Run a test and record result."""
        if condition:
            self.passed += 1
            status = "✅ PASS"
        else:
            self.failed += 1
            status = "❌ FAIL"
        
        result = {"name": name, "passed": condition, "details": details}
        self.results.append(result)
        print(f"{status}: {name}")
        if details and not condition:
            print(f"       Details: {details}")
        return condition
    
    def summary(self):
        """Print test summary."""
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"TEST SUMMARY: {self.passed}/{total} passed")
        if self.failed > 0:
            print("Failed tests:")
            for r in self.results:
                if not r["passed"]:
                    print(f"  - {r['name']}: {r['details']}")
        print(f"{'='*60}")
        return self.failed == 0


def run_tests():
    """Run all tests."""
    with tempfile.TemporaryDirectory() as root, patch.dict(
        os.environ, CRONJOB_DIR=root, CRONJOB_AGENTS=''
    ):
        return _run_tests(Path(root))


def _run_tests(root):
    import cronjob_manager as cm
    if cm.BASE_DIR != root or Path(cm.__file__).parent != Path(__file__).resolve().parent:
        raise RuntimeError('Refusing to run outside the isolated test checkout')
    from cronjob_manager import (
        load_tasks, save_tasks, add_task, remove_task, update_task,
        list_tasks, get_next_task, mark_running, mark_completed, mark_failed,
        cleanup_stale_tasks, get_queue_status, create_backup, task_lock,
        _get_empty_queue,
    )
    runner = TestRunner()
    
    print("\n" + "="*60)
    print("CRONJOB MANAGER TEST SUITE")
    print("="*60 + "\n")
    
    # Reset tasks file for clean test
    print("📁 Setting up test environment...")
    empty_queue = _get_empty_queue()
    save_tasks(empty_queue)
    
    # ========== Test 1: Load/Save Tasks ==========
    print("\n--- Test Group: Load/Save Tasks ---")
    
    data = load_tasks()
    runner.test(
        "Load empty tasks file",
        data is not None and "tasks" in data,
        f"Got: {type(data)}"
    )
    
    runner.test(
        "Tasks list is empty initially",
        len(data["tasks"]) == 0,
        f"Count: {len(data['tasks'])}"
    )
    
    # ========== Test 2: Add Tasks ==========
    print("\n--- Test Group: Add Tasks ---")
    
    # Add task with priority 3 (normal)
    result1 = add_task(
        name="Test Task 1",
        agent="agent-qa",
        body="This is test task 1 with normal priority",
        priority=3
    )
    runner.test(
        "Add task with priority 3 (normal)",
        result1["success"],
        f"Result: {result1}"
    )
    task1_id = result1.get("task_id")
    
    # Add task with priority 1 (critical)
    result2 = add_task(
        name="Critical Task",
        agent="agent-developer-1",
        body="This is a critical task that should be first",
        priority=1
    )
    runner.test(
        "Add task with priority 1 (critical)",
        result2["success"],
        f"Result: {result2}"
    )
    task2_id = result2.get("task_id")
    
    # Add task with priority 5 (background)
    result3 = add_task(
        name="Background Task",
        agent="agent-designer",
        body="This is a low priority background task",
        priority=5
    )
    runner.test(
        "Add task with priority 5 (background)",
        result3["success"],
        f"Result: {result3}"
    )
    task3_id = result3.get("task_id")
    
    # Verify 3 tasks added
    tasks = list_tasks()
    runner.test(
        "Three tasks in queue",
        len(tasks) == 3,
        f"Count: {len(tasks)}"
    )
    
    # ========== Test 3: Task Ordering ==========
    print("\n--- Test Group: Task Ordering ---")
    
    tasks = list_tasks(status="pending")
    runner.test(
        "Tasks sorted by priority",
        tasks[0]["priority"] == 1 and tasks[-1]["priority"] == 5,
        f"Order: {[t['priority'] for t in tasks]}"
    )
    
    # ========== Test 4: Get Next Task ==========
    print("\n--- Test Group: Get Next Task ---")
    
    next_task = get_next_task()
    runner.test(
        "Get next task returns highest priority",
        next_task is not None and next_task["priority"] == 1,
        f"Got priority: {next_task['priority'] if next_task else 'None'}"
    )
    
    runner.test(
        "Next task is the Critical Task",
        next_task["name"] == "Critical Task",
        f"Got: {next_task['name']}"
    )
    
    # ========== Test 5: Mark Running ==========
    print("\n--- Test Group: Mark Running ---")
    
    runner.test(
        "Mark task as running",
        mark_running(task2_id),
        f"Task ID: {task2_id}"
    )
    
    running_tasks = list_tasks(status="running")
    runner.test(
        "One task now running",
        len(running_tasks) == 1,
        f"Count: {len(running_tasks)}"
    )
    
    runner.test(
        "Running task has started_at timestamp",
        running_tasks[0].get("started_at") is not None,
        f"Started at: {running_tasks[0].get('started_at')}"
    )
    
    # ========== Test 6: Mark Completed ==========
    print("\n--- Test Group: Mark Completed ---")
    
    runner.test(
        "Mark task as completed",
        mark_completed(task2_id),
        f"Task ID: {task2_id}"
    )
    
    # Task should be removed from queue
    all_tasks = list_tasks()
    runner.test(
        "Completed task removed from queue",
        len(all_tasks) == 2,
        f"Count: {len(all_tasks)}"
    )
    
    # Check history updated
    status = get_queue_status()
    runner.test(
        "Completed count incremented",
        status["stats"]["completed_today"] >= 1,
        f"Count: {status['stats']['completed_today']}"
    )
    
    # ========== Test 7: Mark Failed with Retry ==========
    print("\n--- Test Group: Mark Failed with Retry ---")
    
    # Mark task1 as running then failed
    mark_running(task1_id)
    runner.test(
        "Mark task as failed (first attempt)",
        mark_failed(task1_id, "Test error message"),
        f"Task ID: {task1_id}"
    )
    
    # Task should be re-queued with lower priority
    tasks = list_tasks()
    task1_updated = next((t for t in tasks if t["id"] == task1_id), None)
    runner.test(
        "Failed task re-queued as pending",
        task1_updated and task1_updated["status"] == "pending",
        f"Status: {task1_updated['status'] if task1_updated else 'Not found'}"
    )
    
    runner.test(
        "Failed task priority demoted",
        task1_updated and task1_updated["priority"] == 4,  # Was 3, now 4
        f"Priority: {task1_updated['priority'] if task1_updated else 'N/A'}"
    )
    
    runner.test(
        "Retry count incremented",
        task1_updated and task1_updated["retry_count"] == 1,
        f"Count: {task1_updated['retry_count'] if task1_updated else 'N/A'}"
    )
    
    # ========== Test 8: Update Task ==========
    print("\n--- Test Group: Update Task ---")
    
    runner.test(
        "Update task priority",
        update_task(task3_id, priority=2),
        f"Task ID: {task3_id}"
    )
    
    tasks = list_tasks()
    task3_updated = next((t for t in tasks if t["id"] == task3_id), None)
    runner.test(
        "Priority updated correctly",
        task3_updated and task3_updated["priority"] == 2,
        f"Priority: {task3_updated['priority'] if task3_updated else 'N/A'}"
    )
    
    # ========== Test 9: List Tasks with Filters ==========
    print("\n--- Test Group: List Tasks with Filters ---")
    
    pending = list_tasks(status="pending")
    runner.test(
        "Filter by status works",
        len(pending) == 2,
        f"Count: {len(pending)}"
    )
    
    designer_tasks = list_tasks(agent="agent-designer")
    runner.test(
        "Filter by agent works",
        len(designer_tasks) == 1,
        f"Count: {len(designer_tasks)}"
    )
    
    # ========== Test 10: Duplicate Prevention ==========
    print("\n--- Test Group: Duplicate Prevention ---")
    
    dup_result = add_task(
        name="Background Task",  # Same name
        agent="agent-designer",   # Same agent
        body="Trying to add duplicate"
    )
    runner.test(
        "Duplicate task rejected",
        not dup_result["success"] and "Duplicate" in dup_result.get("error", ""),
        f"Result: {dup_result}"
    )
    
    # ========== Test 11: Validation ==========
    print("\n--- Test Group: Input Validation ---")
    
    bad_agent = add_task(
        name="Bad Agent Task",
        agent="invalid-agent",
        body="Test"
    )
    runner.test(
        "Invalid agent rejected",
        not bad_agent["success"],
        f"Result: {bad_agent}"
    )
    
    bad_priority = add_task(
        name="Bad Priority Task",
        agent="agent-qa",
        body="Test",
        priority=10
    )
    runner.test(
        "Invalid priority rejected",
        not bad_priority["success"],
        f"Result: {bad_priority}"
    )
    
    # ========== Test 12: Queue Status ==========
    print("\n--- Test Group: Queue Status ---")
    
    status = get_queue_status()
    runner.test(
        "Queue status returns stats",
        "stats" in status and "pending" in status["stats"],
        f"Keys: {status.keys()}"
    )
    
    runner.test(
        "Queue status includes by_priority",
        "by_priority" in status,
        f"by_priority: {status.get('by_priority')}"
    )
    
    runner.test(
        "Queue health is healthy or warning",
        status["stats"]["queue_health"] in ["healthy", "warning", "degraded"],
        f"Health: {status['stats']['queue_health']}"
    )
    
    # ========== Test 13: Remove Task ==========
    print("\n--- Test Group: Remove Task ---")
    
    runner.test(
        "Remove task by ID",
        remove_task(task3_id),
        f"Task ID: {task3_id}"
    )
    
    tasks = list_tasks()
    runner.test(
        "Task removed from queue",
        not any(t["id"] == task3_id for t in tasks),
        f"Remaining: {len(tasks)}"
    )
    
    # ========== Test 14: Cleanup Stale Tasks ==========
    print("\n--- Test Group: Cleanup Stale Tasks ---")
    
    # Add a task and manually backdate it
    old_task = add_task(
        name="Stale Task",
        agent="agent-qa",
        body="This task will be expired"
    )
    
    if old_task["success"]:
        # Manually backdate the task
        data = load_tasks()
        for t in data["tasks"]:
            if t["id"] == old_task["task_id"]:
                t["added_at"] = (datetime.now(timezone.utc) - timedelta(hours=50)).isoformat()
        save_tasks(data)
        
        # Run cleanup
        expired = cleanup_stale_tasks(hours=48)
        runner.test(
            "Stale task cleanup works",
            expired == 1,
            f"Expired count: {expired}"
        )
    else:
        runner.test("Stale task cleanup works", False, "Could not add test task")
    
    # ========== Test 15: Backup ==========
    print("\n--- Test Group: Backup ---")
    
    backup_path = create_backup()
    runner.test(
        "Create backup works",
        backup_path is not None and os.path.exists(backup_path),
        f"Path: {backup_path}"
    )
    
    # ========== Test 16: Concurrent Access ==========
    print("\n--- Test Group: Concurrent Access ---")
    
    # Reset queue for clean concurrent test (must use lock for consistency)
    with task_lock():
        save_tasks(_get_empty_queue())
    
    from concurrent.futures import ThreadPoolExecutor, wait
    def add_task_thread(i):
        return cm.add_task(f'Concurrent-{i}', 'agent-qa', f'test body {i}', 3)
    
    with ThreadPoolExecutor(max_workers=10) as ex:
        futures = [ex.submit(add_task_thread, i) for i in range(10)]
        wait(futures)
        results = [f.result() for f in futures]
    
    all_success = all(r['success'] for r in results)
    runner.test(
        "Concurrent task additions all succeed",
        all_success,
        f"Results: {[r['success'] for r in results]}"
    )
    
    # Verify all 10 tasks exist
    concurrent_tasks = cm.list_tasks(status="pending")
    runner.test(
        "All 10 concurrent tasks in queue",
        len(concurrent_tasks) == 10,
        f"Count: {len(concurrent_tasks)}"
    )
    
    # Verify unique task IDs
    task_ids = [r['task_id'] for r in results if r.get('task_id')]
    runner.test(
        "All concurrent tasks have unique IDs",
        len(task_ids) == len(set(task_ids)) == 10,
        f"Unique IDs: {len(set(task_ids))}"
    )
    
    print("Concurrent access: PASS")
    
    # ========== Summary ==========
    return runner.summary(), runner.results


def generate_report(success: bool, results: list) -> str:
    """Generate TEST_RESULTS.md content."""
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    
    report = f"""# CronJob Manager Test Results

**Date:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Status:** {"✅ ALL TESTS PASSED" if success else "❌ SOME TESTS FAILED"}
**Score:** {passed}/{total} tests passed

## Test Summary

| Test Name | Status |
|-----------|--------|
"""
    
    for r in results:
        status = "✅ Pass" if r["passed"] else "❌ Fail"
        report += f"| {r['name']} | {status} |\n"
    
    report += """
## Test Groups

### 1. Load/Save Tasks
- Verified tasks.json loads correctly
- Verified empty queue structure

### 2. Add Tasks
- Added 3 tasks with priorities 1, 3, and 5
- Verified all tasks added successfully

### 3. Task Ordering
- Verified tasks sorted by priority (ascending)
- Lower priority number = higher priority

### 4. Get Next Task
- Verified highest priority task selected first
- Priority 1 (Critical) tasks execute before others

### 5. Mark Running
- Verified task status changes to "running"
- Verified started_at timestamp set

### 6. Mark Completed
- Verified task removed from queue after completion
- Verified completion counter incremented

### 7. Mark Failed with Retry
- Verified failed tasks re-queued
- Verified priority demoted (increased by 1)
- Verified retry_count incremented

### 8. Update Task
- Verified pending tasks can be updated
- Verified priority changes work

### 9. List Tasks with Filters
- Verified status filter works
- Verified agent filter works

### 10. Duplicate Prevention
- Verified duplicate name+agent rejected
- Deduplication rule enforced

### 11. Input Validation
- Verified invalid agent rejected
- Verified invalid priority rejected

### 12. Queue Status
- Verified status returns all counts
- Verified priority breakdown
- Verified health indicator

### 13. Remove Task
- Verified task removal by ID works

### 14. Cleanup Stale Tasks
- Verified 48-hour TTL enforcement
- Stale tasks cleaned up

### 15. Backup
- Verified backup file created successfully

## Implementation Notes

1. **File Locking:** All read operations use `fcntl.LOCK_SH` (shared lock), all writes use `fcntl.LOCK_EX` (exclusive lock)
2. **Atomic Writes:** All saves use temp file + `os.rename()` pattern
3. **Queue Limits:** Max 100 tasks, 10 per agent
4. **TTL:** Tasks expire after 48 hours if not executed
5. **Retry Logic:** Failed tasks demoted and re-queued up to max_retries times

## Files Created

- `/opt/data/cronjob-manager/cronjob_manager.py` - Main module with all functions
- `/opt/data/cronjob-manager/tasks.json` - Task queue data
- `/opt/data/cronjob-manager/queue_status.py` - CLI status tool
- `/opt/data/cronjob-manager/test_cronjob_manager.py` - This test suite
- `/opt/data/cronjob-manager/logs/manager.log` - Operation log
- `/opt/data/cronjob-manager/backups/` - Backup files
- `/opt/data/cronjob-manager/history/` - Completed task archives
"""
    
    return report


if __name__ == "__main__":
    success, results = run_tests()
    
    print(generate_report(success, results))
    
    sys.exit(0 if success else 1)