# CronJob Manager

A single-queue task management system designed to replace multiple individual cron jobs with a unified, priority-based queue system.

## Features

- **File Locking** - Thread-safe operations with `fcntl.flock()` for concurrent access
- **Atomic Writes** - Uses temp file + rename pattern to prevent data corruption
- **Priority Queue** - 5-level priority system (1=Critical, 5=Background)
- **48h TTL Cleanup** - Automatic removal of stale tasks
- **Retry Logic** - Failed tasks retry with priority demotion
- **Queue Limits** - Max 100 tasks total, 10 per agent
- **No Dependencies** - Uses only Python standard library

## Step-by-Step Deployment Guide

### Step 1: Clone the Repository

```bash
git clone https://github.com/hossainshakhawat/hermes-cronjob.git
cd hermes-cronjob
```

### Step 2: Verify Installation

```bash
# Run tests to verify everything works
python test_cronjob_manager.py
# Expected: 36/36 tests pass

python -m unittest test_scheduler
# Expected: 10/10 tests pass
```

### Step 3: Initialize the Queue

```bash
# Create tasks.json from template
cp tasks.json.template tasks.json

# Verify queue is empty
python queue_status.py
```

### Step 4: Configure Agents (Optional)

Skip this step to use default agents. For custom agents:

```bash
# Option A: Environment variable
export CRONJOB_AGENTS="agent-custom-1,agent-custom-2"

# Option B: Config file
cp agents.json.template agents.json
# Edit agents.json with your agent list
```

### Step 5: Pause Existing Cron Jobs

If migrating from individual cron jobs, pause them first:

```bash
hermes cron pause "Idle task pickup: Designer Agent"
hermes cron pause "Idle task pickup: Developer-1 Agent"
hermes cron pause "Idle task pickup: QA Agent"
hermes cron pause "Jira PR merge watcher (KAN)"
# ... pause all agent cron jobs
```

### Step 6: Seed the Queue with Recurring Tasks

```bash
# List available task templates
python task_templates.py list

# Add all recurring tasks to the queue
python task_templates.py seed

# Or seed tasks for a specific agent
python task_templates.py seed-agent --agent agent-qa
```

### Step 7: Verify Queue Status

```bash
python queue_status.py
```

Expected output:
```
============================================================
  CRONJOB MANAGER - QUEUE STATUS
============================================================

📊 Queue Health: HEALTHY
   Pending tasks:  14
   Running tasks:  0

📌 By Priority:
   🔴 Critical: 1
   🟠 High: 2
   🟡 Normal: 2
   🟢 Low: 7
   ⚪ Background: 2
============================================================
```

### Step 8: Create Hermes Cron Job

Create a single hourly cron job to run the scheduler:

```bash
hermes cron create \
  --name "CronJob Manager Scheduler" \
  --schedule "0 * * * *" \
  --prompt "Run the CronJob Manager scheduler:
1. cd /opt/data/hermes-cronjob
2. python3 -c 'import cronjob_manager as cm; result = cm.run_scheduler(); print(result)'
3. Report what task was executed
4. If queue is empty, run: python3 task_templates.py seed"
```

### Step 9: Monitor the System

```bash
# Check queue status anytime
python queue_status.py

# View logs
tail -f logs/manager.log

# List all tasks
python -c "import cronjob_manager as cm; print(cm.list_tasks())"

# Check cron job status
hermes cron list
```

### Step 10: Manual Operations (When Needed)

```python
import cronjob_manager as cm

# Add a one-off task
cm.add_task(
    name="Urgent fix needed",
    agent="agent-developer-1",
    body="Fix the login bug in production",
    priority=1  # Critical
)

# Remove a task
cm.remove_task("task-uuid-here")

# Mark stuck task as failed
cm.mark_failed("task-uuid", error="Worker timeout")

# Clean up old tasks
cm.cleanup_stale_tasks(hours=48)

# Re-seed recurring tasks
from task_templates import seed_queue
seed_queue()
```

---

## Quick Start

```python
from cronjob_manager import add_task, list_tasks, run_scheduler

# Add a task
result = add_task(
    name="Review PR #42",
    agent="agent-developer-1",
    body="Review and approve PR #42 in myapp repo",
    priority=2  # High priority
)

# List all tasks
tasks = list_tasks()

# Run the scheduler (processes one task)
run_scheduler()
```

## Usage

```bash
# Run the scheduler directly
python cronjob_manager.py

# Get queue status
python queue_status.py

# Run tests
python test_cronjob_manager.py
```

Note: The module is designed to be imported and used programmatically. See API Reference below.

## Priority Levels

| Priority | Level | Use Case |
|----------|-------|----------|
| 1 | Critical | Urgent production issues |
| 2 | High | Time-sensitive tasks |
| 3 | Normal | Standard work items |
| 4 | Low | Can wait |
| 5 | Background | Runs when idle |

Tasks at higher priority (lower number) are processed first. Failed tasks are retried with priority demotion (e.g., P2 → P3 on first failure).

## Valid Agents

The following agents are configured by default:

| Agent | Purpose |
|-------|--------|
| `agent-jira` | Jira housekeeping, idle task monitoring |
| `agent-designer` | Design work |
| `agent-developer-1` | Development |
| `agent-developer-2` | Development |
| `agent-developer-3` | Development |
| `agent-qa` | Quality assurance, testing |
| `agent-video-voice` | Video and voice/audio tasks |
| `agent-reviewer-1` | Code review |
| `agent-reviewer-2` | Code review |

Custom agents can be configured via environment variable or config file (see Configuration section).

## Task Templates

The `task_templates.py` module defines recurring tasks for each agent.

### Available Templates (14 total)

| Priority | Task | Agent |
|----------|------|-------|
| P1 Critical | Jira Idle Task Monitor | agent-jira |
| P2 High | PR Merge Watcher | agent-qa |
| P2 High | PR Developer Follow-up | agent-developer-1 |
| P3 Normal | QA Test PRs with QA Tickets | agent-qa |
| P3 Normal | PR Fan-out | agent-qa |
| P4 Low | Designer Idle Pickup | agent-designer |
| P4 Low | Developer-1/2/3 Idle Pickup | agent-developer-* |
| P4 Low | QA Idle Pickup | agent-qa |
| P4 Low | Video/Voice Idle Pickup | agent-video-voice |
| P4 Low | Reviewer-1/2 Idle Pickup | agent-reviewer-* |
| P5 Background | Queue Cleanup | agent-qa |
| P5 Background | Daily Backup | agent-qa |

### Template Commands

```bash
# List all templates
python task_templates.py list

# Seed queue with all recurring tasks
python task_templates.py seed

# Seed tasks for specific agent
python task_templates.py seed-agent --agent agent-developer-1

# Force re-add (creates duplicates)
python task_templates.py seed --force
```

### Programmatic Usage

```python
from task_templates import seed_queue, seed_agent, list_templates

# Add all recurring tasks (skips existing)
result = seed_queue()
print(f"Added {result['added_count']} tasks")

# Add tasks for one agent
result = seed_agent('agent-qa')
```

## API Reference

### Core Functions

#### `add_task(name, agent, body, priority=3, max_retries=3, source=None)`
Add a new task to the queue.

**Parameters:**
- `name` (str): Human-readable task name (max 100 chars)
- `agent` (str): Target agent (e.g., "agent-developer-1")
- `body` (str): Full task instructions (max 5000 chars)
- `priority` (int, optional): 1-5, default 3
- `max_retries` (int, optional): Max retry attempts, default 3
- `source` (str, optional): What triggered this task

**Returns:** `{"success": True, "task_id": "uuid", "position": int}` or `{"success": False, "error": "reason"}`

#### `list_tasks(status=None, agent=None)`
Query tasks with optional filters.

**Parameters:**
- `status` (str, optional): "pending", "running", "completed", "failed"
- `agent` (str, optional): Filter by agent

**Returns:** List of task dicts sorted by priority then added_at

#### `remove_task(task_id)`
Remove a task from the queue by ID.

**Returns:** True if removed, False if not found

#### `update_task(task_id, **updates)`
Update an existing pending task. Allowed fields: priority, body, max_retries.

**Returns:** True if updated, False otherwise

#### `get_next_task()`
Get the highest-priority pending task.

**Returns:** Task dict or None if no pending tasks

#### `mark_running(task_id)`
Mark a task as running (sets started_at timestamp).

**Returns:** True if marked, False otherwise

#### `mark_completed(task_id)`
Mark a task as completed (archives and removes from queue).

**Returns:** True if completed, False otherwise

#### `mark_failed(task_id, error=None)`
Mark a task as failed. Retries with priority demotion if under max_retries.

**Returns:** True if updated, False otherwise

#### `cleanup_stale_tasks(hours=48)`
Remove pending tasks older than specified hours (TTL enforcement).

**Returns:** Number of tasks cleaned up

#### `get_queue_status()`
Get overall queue statistics.

**Returns:**
```python
{
    "stats": {
        "pending": 10,
        "running": 1,
        "completed_today": 5,
        "failed_today": 1,
        "queue_health": "healthy"
    },
    "by_priority": {"1_critical": 2, "2_high": 3, ...},
    "by_agent": {"agent-developer-1": 5, ...},
    "total_tasks": 11
}
```

#### `run_scheduler()`
Main scheduler - picks and executes the next task.

Dispatch uses `hermes chat --oneshot -q` with the target role and instructions
in one query. Roles are instructions, not separate profiles or permission
boundaries. Only enqueue trusted work.

Only one claim can run at a time. If a worker disappears, pause dispatch and
inspect `list_tasks(status="running")`. Confirm the worker has stopped and
check its output before clearing the claim. For completed work, call
`mark_completed(task_id)`; for confirmed interrupted work safe to retry, call
`mark_failed(task_id, "interrupted")` (normal retry limits apply). Verify the
change before resuming. Do not retry an uncertain outcome based on age alone.

**Returns:** Execution result dictionary

## File Structure

```
hermes-cronjob/
├── cronjob_manager.py      # Main module with full API
├── task_templates.py       # Recurring task templates
├── queue_status.py         # CLI status helper
├── test_cronjob_manager.py # Test suite (36 tests)
├── test_scheduler.py       # Scheduler tests (10 tests)
├── tasks.json              # Task queue (runtime)
├── tasks.json.template     # Queue template
├── agents.json.template    # Agent configuration template
├── requirements.txt        # Dependencies (stdlib only)
├── logs/                   # Log files
│   └── manager.log
├── backups/                # Automatic backups
└── history/                # Completed task history
```

## Configuration

### Custom Agents

Agents can be configured in three ways (in order of precedence):

1. **Environment variable:**
   ```bash
   export CRONJOB_AGENTS="agent-custom-1,agent-custom-2"
   ```

2. **Config file:** Copy `agents.json.template` to `agents.json` and edit.

3. **Defaults:** Built-in agent list used if no config found.

### Queue Settings

Default settings in `cronjob_manager.py`:

```python
MAX_QUEUE_SIZE = 100      # Maximum tasks in queue
MAX_TASKS_PER_AGENT = 10  # Per-agent limit
TASK_TTL_HOURS = 48       # Task expiration
DEFAULT_MAX_RETRIES = 3   # Retry attempts
```

## Error Handling

Functions return error information in their response:

- **Queue full** - `{"success": False, "error": "Queue full (100 pending tasks)"}`
- **Agent limit** - `{"success": False, "error": "Agent X has max 10 pending tasks"}`
- **Invalid agent** - `{"success": False, "error": "Invalid agent..."}`
- **Duplicate task** - `{"success": False, "error": "Duplicate task already pending"}`
- **Invalid priority** - `{"success": False, "error": "Priority must be 1-5"}`

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Queue full | Remove stale tasks: `cm.cleanup_stale_tasks(24)` |
| Task stuck in "running" | Mark failed: `cm.mark_failed(task_id, "timeout")` |
| Rate limits | Verify old cron jobs are paused |
| No tasks executing | Check cron job: `hermes cron list` |
| Invalid agent error | Check `DEFAULT_AGENTS` or set `CRONJOB_AGENTS` env var |

## Testing

```bash
# Run both offline suites (Python 3.11+)
python test_cronjob_manager.py   # 36 tests
python -m unittest test_scheduler # 10 tests
```

## Concurrency Safety

The manager uses three key mechanisms for safe concurrent access:

1. **Task Lock (`task_lock()` context manager)**
   - Exclusive lock around entire read-modify-write cycles
   - Prevents race conditions in concurrent operations
   - Uses `fcntl.flock` with a separate lock file

2. **File Locking (`fcntl.flock`)**
   - Shared locks for reads (multiple readers OK)
   - Exclusive locks for writes (single writer)

3. **Atomic Writes**
   - Write to temp file first
   - Rename to target (atomic on POSIX)
   - Prevents partial writes on crash

## License

MIT