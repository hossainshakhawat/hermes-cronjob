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
task = add_task(
    agent_id="agent-developer-1",
    task_type="code_review",
    payload={"pr_number": 42, "repo": "myapp"},
    priority=2  # High priority
)

# List all tasks
tasks = list_tasks()

# Run the scheduler (processes one task)
run_scheduler()
```

## CLI Usage

```bash
# Add a task
python cronjob_manager.py add \
  --agent agent-developer-1 \
  --type code_review \
  --payload '{"pr": 42}' \
  --priority 2

# List all tasks
python cronjob_manager.py list

# List tasks for specific agent
python cronjob_manager.py list --agent agent-qa

# Process next task
python cronjob_manager.py process

# Get queue status
python queue_status.py

# Clean expired tasks
python cronjob_manager.py cleanup
```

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

#### `add_task(agent_id, task_type, payload, priority=3, max_retries=3)`
Add a new task to the queue.

**Parameters:**
- `agent_id` (str): Target agent (e.g., "agent-developer-1")
- `task_type` (str): Task type identifier
- `payload` (dict): Task data
- `priority` (int, optional): 1-5, default 3
- `max_retries` (int, optional): Max retry attempts, default 3

**Returns:** Task dict with `id`, `status`, timestamps

#### `list_tasks(agent_id=None, status=None, priority=None)`
Query tasks with optional filters.

**Parameters:**
- `agent_id` (str, optional): Filter by agent
- `status` (str, optional): "pending", "processing", "completed", "failed"
- `priority` (int, optional): Filter by priority level

**Returns:** List of task dicts

#### `get_task(task_id)`
Get a specific task by ID.

#### `update_task_status(task_id, status, result=None, error=None)`
Update task status after processing.

#### `get_next_task(agent_id=None)`
Get the highest-priority pending task.

#### `run_scheduler()`
Process the next available task.

#### `cleanup_expired_tasks()`
Remove tasks older than 48 hours (TTL).

### Queue Management

#### `get_queue_stats()`
Returns queue statistics:
```python
{
    "total": 15,
    "pending": 10,
    "processing": 2,
    "completed": 2,
    "failed": 1,
    "by_priority": {1: 2, 2: 5, 3: 8},
    "by_agent": {"agent-developer-1": 5, ...}
}
```

#### `cancel_task(task_id)`
Cancel a pending task.

#### `retry_task(task_id)`
Manually retry a failed task.

## Valid Agents

- `agent-qa` - Quality assurance
- `agent-developer-1`, `agent-developer-2`, `agent-developer-3` - Development
- `agent-designer` - Design work
- `agent-reviewer-1`, `agent-reviewer-2` - Code review
- `agent-ios` - iOS development
- `agent-video` - Video processing
- `agent-voice` - Voice/audio tasks

## File Structure

```
hermes-cronjob/
├── cronjob_manager.py      # Main module with full API
├── queue_status.py         # CLI status helper
├── test_cronjob_manager.py # Test suite (33 tests)
├── tasks.json.template     # Queue template
├── requirements.txt        # Dependencies (stdlib only)
├── logs/                   # Log files
│   └── manager.log
├── backups/                # Automatic backups
└── history/                # Completed task history
```

## Configuration

Default settings in `cronjob_manager.py`:

```python
MAX_QUEUE_SIZE = 100      # Maximum tasks in queue
MAX_TASKS_PER_AGENT = 10  # Per-agent limit
TASK_TTL_HOURS = 48       # Task expiration
DEFAULT_MAX_RETRIES = 3   # Retry attempts
```

## Error Handling

- **QueueFullError** - Queue at capacity (100 tasks)
- **AgentLimitError** - Agent has 10 pending tasks
- **InvalidAgentError** - Unknown agent ID
- **TaskNotFoundError** - Task ID doesn't exist
- **InvalidPriorityError** - Priority not 1-5

## Testing

```bash
# Run all tests
python -m pytest test_cronjob_manager.py -v

# Run with coverage
python -m pytest test_cronjob_manager.py --cov=cronjob_manager

# 33/33 tests passing
```

## Concurrency Safety

The manager uses two key mechanisms for safe concurrent access:

1. **File Locking (`fcntl.flock`)**
   - Shared locks for reads (multiple readers OK)
   - Exclusive locks for writes (single writer)

2. **Atomic Writes**
   - Write to temp file first
   - Rename to target (atomic on POSIX)
   - Prevents partial writes on crash

## License

MIT
