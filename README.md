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

## Installation

```bash
git clone https://github.com/hossainshakhawat/hermes-cronjob.git
cd hermes-cronjob

# No pip install needed - stdlib only
python cronjob_manager.py --help
```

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

## File Structure

```
hermes-cronjob/
├── cronjob_manager.py      # Main module with full API
├── task_templates.py       # Recurring task templates
├── queue_status.py         # CLI status helper
├── test_cronjob_manager.py # Test suite (36 tests)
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

## Testing

```bash
# Run both offline suites (Python 3.11+)
python test_cronjob_manager.py
python -m unittest test_scheduler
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

## Task Templates

The `task_templates.py` module defines recurring tasks for each agent.

### List Available Templates
```bash
python task_templates.py list
```

### Seed Queue with All Recurring Tasks
```bash
python task_templates.py seed
```

### Seed Tasks for Specific Agent
```bash
python task_templates.py seed-agent --agent agent-developer-1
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

## License

MIT