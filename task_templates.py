#!/usr/bin/env python3
"""Recurring Task Templates for CronJob Manager.

This module defines standard recurring tasks for each agent.
Use seed_queue() to initialize the queue with these tasks.
"""

import sys
from pathlib import Path

# Add parent dir to path for imports
sys.path.insert(0, str(Path(__file__).parent))

import cronjob_manager as cm

# ============================================================================
# RECURRING TASK TEMPLATES
# ============================================================================

RECURRING_TASKS = [
    # -------------------------------------------------------------------------
    # Priority 2: High - PR Automation
    # -------------------------------------------------------------------------
    {
        "name": "PR Merge Watcher",
        "agent": "agent-qa",
        "priority": 2,
        "body": """Check all Jira tickets in 'In Review' status in project KAN.

For each ticket with a PR link:
1. Use gh CLI to check if PR is merged
2. If merged, transition ticket to 'Done'
3. Add comment with merge details (commit SHA, merge date)
4. If PR is closed without merge, add comment and leave in Review

Report: List of tickets processed and their new status."""
    },
    {
        "name": "PR Developer Follow-up",
        "agent": "agent-developer-1",
        "priority": 2,
        "body": """Check open PRs with unresolved review comments in project KAN.

For each PR with pending comments:
1. Read the review comments
2. Address each comment with code fixes
3. Push the fixes
4. Reply to each reviewer comment explaining the fix
5. Update the Jira ticket with progress

Report: PRs addressed and comments resolved."""
    },
    
    # -------------------------------------------------------------------------
    # Priority 3: Normal - QA Tasks
    # -------------------------------------------------------------------------
    {
        "name": "QA Re-review PRs",
        "agent": "agent-qa",
        "priority": 3,
        "body": """Re-review PRs that have new commits since last review.

For each PR in project KAN:
1. Check if new commits exist since last review
2. If yes, review the new changes
3. Verify review comments were addressed
4. Approve if fixes are good, or request more changes
5. Update Jira ticket with review status

Report: PRs reviewed and verdicts."""
    },
    {
        "name": "PR Fan-out",
        "agent": "agent-qa",
        "priority": 3,
        "body": """Create QA and reviewer tickets for new PRs.

For each new PR without linked QA ticket:
1. Create a QA test ticket in Jira
2. Create a code review ticket
3. Link tickets to the PR
4. Assign appropriate agent labels

Report: Tickets created for new PRs."""
    },
    
    # -------------------------------------------------------------------------
    # Priority 4: Low - Idle Task Pickups
    # -------------------------------------------------------------------------
    {
        "name": "Designer Idle Pickup",
        "agent": "agent-designer",
        "priority": 4,
        "body": """Check Jira for unassigned design tasks.

1. Search for tickets with label 'agent-designer' in 'To Do' status
2. Sort by priority, pick the highest priority ticket
3. Move ticket to 'In Progress'
4. Start working on the design task
5. Update ticket with progress

Project: KAN
Report: Ticket picked up and initial progress."""
    },
    {
        "name": "Developer-1 Idle Pickup",
        "agent": "agent-developer-1",
        "priority": 4,
        "body": """Check Jira for unassigned development tasks.

1. Search for tickets with label 'agent-developer-1' in 'To Do' status
2. Sort by priority, pick the highest priority ticket
3. Move ticket to 'In Progress'
4. Start working on the development task
5. Create branch, implement, push PR

Project: KAN
Report: Ticket picked up and work started."""
    },
    {
        "name": "Developer-2 Idle Pickup",
        "agent": "agent-developer-2",
        "priority": 4,
        "body": """Check Jira for unassigned development tasks.

1. Search for tickets with label 'agent-developer-2' in 'To Do' status
2. Sort by priority, pick the highest priority ticket
3. Move ticket to 'In Progress'
4. Start working on the development task
5. Create branch, implement, push PR

Project: KAN
Report: Ticket picked up and work started."""
    },
    {
        "name": "Developer-3 Idle Pickup",
        "agent": "agent-developer-3",
        "priority": 4,
        "body": """Check Jira for unassigned development tasks.

1. Search for tickets with label 'agent-developer-3' in 'To Do' status
2. Sort by priority, pick the highest priority ticket
3. Move ticket to 'In Progress'
4. Start working on the development task
5. Create branch, implement, push PR

Project: KAN
Report: Ticket picked up and work started."""
    },
    {
        "name": "QA Idle Pickup",
        "agent": "agent-qa",
        "priority": 4,
        "body": """Check Jira for unassigned QA tasks.

1. Search for tickets with label 'agent-qa' in 'To Do' status
2. Sort by priority, pick the highest priority ticket
3. Move ticket to 'In Progress'
4. Start testing
5. Document test results and update ticket

Project: KAN
Report: Ticket picked up and testing started."""
    },
    {
        "name": "Video/Voice Idle Pickup",
        "agent": "agent-video-voice",
        "priority": 4,
        "body": """Check Jira for unassigned video/voice tasks.

1. Search for tickets with label 'agent-video-voice' in 'To Do' status
2. Sort by priority, pick the highest priority ticket
3. Move ticket to 'In Progress'
4. Start working on video/voice task
5. Update ticket with progress

Project: KAN
Report: Ticket picked up and work started."""
    },
    {
        "name": "Reviewer-1 Idle Pickup",
        "agent": "agent-reviewer",
        "priority": 4,
        "body": """Check Jira for unassigned review tasks.

1. Search for tickets with label 'agent-reviewer' in 'To Do' status
2. Sort by priority, pick the highest priority ticket
3. Move ticket to 'In Progress'
4. Perform the review
5. Update ticket with review results

Project: KAN
Report: Ticket picked up and review completed."""
    },
    {
        "name": "Reviewer-2 Idle Pickup",
        "agent": "agent-reviewer-2",
        "priority": 4,
        "body": """Check Jira for unassigned review tasks.

1. Search for tickets with label 'agent-reviewer-2' in 'To Do' status
2. Sort by priority, pick the highest priority ticket
3. Move ticket to 'In Progress'
4. Perform the review
5. Update ticket with review results

Project: KAN
Report: Ticket picked up and review completed."""
    },
    {
        "name": "iOS Developer Idle Pickup",
        "agent": "agent-ios-developer",
        "priority": 4,
        "body": """Check Jira for unassigned iOS development tasks.

1. Search for tickets with label 'agent-ios-developer' in 'To Do' status
2. Sort by priority, pick the highest priority ticket
3. Move ticket to 'In Progress'
4. Start iOS development work
5. Update ticket with progress

Project: KAN
Report: Ticket picked up and work started."""
    },
    
    # -------------------------------------------------------------------------
    # Priority 5: Background - Maintenance
    # -------------------------------------------------------------------------
    {
        "name": "Queue Cleanup",
        "agent": "agent-qa",
        "priority": 5,
        "body": """Perform queue maintenance tasks.

1. Run cleanup_stale_tasks(48) to remove tasks older than 48 hours
2. Check for stuck 'running' tasks (started > 2 hours ago)
3. Report queue health status
4. If queue is nearly empty, suggest re-seeding recurring tasks

Report: Cleanup results and queue health."""
    },
    {
        "name": "Daily Backup",
        "agent": "agent-qa",
        "priority": 5,
        "body": """Create daily backup of tasks.json.

1. Call create_backup() function
2. Verify backup file was created
3. Clean up backups older than 7 days
4. Report backup status

Report: Backup created and old backups cleaned."""
    },
]


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def task_exists(name: str, agent: str) -> bool:
    """Check if a task with given name and agent already exists in queue."""
    tasks = cm.list_tasks(status='pending')
    for task in tasks:
        if task['name'] == name and task['agent'] == agent:
            return True
    return False


def seed_queue(force: bool = False) -> dict:
    """Add all recurring tasks that aren't already in queue.
    
    Args:
        force: If True, add tasks even if they already exist (creates duplicates)
    
    Returns:
        dict with 'added' and 'skipped' counts
    """
    added = []
    skipped = []
    
    for task in RECURRING_TASKS:
        if not force and task_exists(task['name'], task['agent']):
            skipped.append(task['name'])
            continue
        
        result = cm.add_task(
            name=task['name'],
            agent=task['agent'],
            body=task['body'],
            priority=task['priority']
        )
        
        if result.get('success'):
            added.append(task['name'])
        else:
            skipped.append(f"{task['name']} (error: {result.get('error')})")
    
    return {
        'added': added,
        'skipped': skipped,
        'added_count': len(added),
        'skipped_count': len(skipped)
    }


def seed_agent(agent: str) -> dict:
    """Add recurring tasks for a specific agent only."""
    added = []
    skipped = []
    
    for task in RECURRING_TASKS:
        if task['agent'] != agent:
            continue
            
        if task_exists(task['name'], task['agent']):
            skipped.append(task['name'])
            continue
        
        result = cm.add_task(
            name=task['name'],
            agent=task['agent'],
            body=task['body'],
            priority=task['priority']
        )
        
        if result.get('success'):
            added.append(task['name'])
        else:
            skipped.append(f"{task['name']} (error: {result.get('error')})")
    
    return {
        'agent': agent,
        'added': added,
        'skipped': skipped
    }


def list_templates() -> list:
    """List all available task templates."""
    return [
        {
            'name': t['name'],
            'agent': t['agent'],
            'priority': t['priority']
        }
        for t in RECURRING_TASKS
    ]


def get_template(name: str) -> dict:
    """Get a specific task template by name."""
    for task in RECURRING_TASKS:
        if task['name'] == name:
            return task
    return None


# ============================================================================
# CLI
# ============================================================================

if __name__ == '__main__':
    import argparse
    import json
    
    parser = argparse.ArgumentParser(description='Manage recurring task templates')
    parser.add_argument('command', choices=['list', 'seed', 'seed-agent'],
                        help='Command to run')
    parser.add_argument('--agent', '-a', help='Agent name (for seed-agent)')
    parser.add_argument('--force', '-f', action='store_true',
                        help='Force add even if task exists')
    parser.add_argument('--json', '-j', action='store_true',
                        help='Output as JSON')
    
    args = parser.parse_args()
    
    if args.command == 'list':
        templates = list_templates()
        if args.json:
            print(json.dumps(templates, indent=2))
        else:
            print(f"\n{'='*60}")
            print("RECURRING TASK TEMPLATES")
            print(f"{'='*60}\n")
            for t in templates:
                print(f"  [{t['priority']}] {t['name']}")
                print(f"      Agent: {t['agent']}")
                print()
    
    elif args.command == 'seed':
        result = seed_queue(force=args.force)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"\nSeeded queue:")
            print(f"  Added: {result['added_count']}")
            print(f"  Skipped: {result['skipped_count']}")
            if result['added']:
                print(f"\nAdded tasks:")
                for name in result['added']:
                    print(f"  + {name}")
            if result['skipped']:
                print(f"\nSkipped tasks:")
                for name in result['skipped']:
                    print(f"  - {name}")
    
    elif args.command == 'seed-agent':
        if not args.agent:
            print("Error: --agent required for seed-agent command")
            sys.exit(1)
        result = seed_agent(args.agent)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"\nSeeded tasks for {args.agent}:")
            if result['added']:
                for name in result['added']:
                    print(f"  + {name}")
            if result['skipped']:
                for name in result['skipped']:
                    print(f"  - {name} (already exists)")