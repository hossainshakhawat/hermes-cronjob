#!/usr/bin/env python3
"""
Queue Status CLI - Show current CronJob Manager queue status
"""

import sys
from cronjob_manager import get_queue_status, list_tasks, load_tasks


def print_header(title: str):
    """Print a formatted header."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def print_status():
    """Print comprehensive queue status."""
    status = get_queue_status()
    stats = status["stats"]
    
    print_header("CRONJOB MANAGER - QUEUE STATUS")
    
    # Overall stats
    print(f"\n📊 Queue Health: {stats['queue_health'].upper()}")
    print(f"   Pending tasks:  {stats['pending']}")
    print(f"   Running tasks:  {stats['running']}")
    print(f"   Completed today: {stats['completed_today']}")
    print(f"   Failed today:    {stats['failed_today']}")
    
    if stats['last_execution']:
        print(f"   Last execution: {stats['last_execution']}")
    
    # By priority
    by_priority = status["by_priority"]
    if any(v > 0 for v in by_priority.values()):
        print("\n📌 By Priority:")
        priority_labels = {
            "1_critical": "🔴 Critical",
            "2_high": "🟠 High",
            "3_normal": "🟡 Normal",
            "4_low": "🟢 Low",
            "5_background": "⚪ Background"
        }
        for key, label in priority_labels.items():
            count = by_priority.get(key, 0)
            if count > 0:
                print(f"   {label}: {count}")
    
    # By agent
    by_agent = status["by_agent"]
    if by_agent:
        print("\n🤖 By Agent:")
        for agent, count in sorted(by_agent.items()):
            print(f"   {agent}: {count}")
    
    # Show pending tasks
    pending = list_tasks(status="pending")
    if pending:
        print(f"\n📋 Pending Tasks ({len(pending)}):")
        print("-" * 60)
        for i, task in enumerate(pending[:10], 1):  # Show first 10
            priority_icons = {1: "🔴", 2: "🟠", 3: "🟡", 4: "🟢", 5: "⚪"}
            icon = priority_icons.get(task["priority"], "⚪")
            print(f"   {i}. {icon} [{task['priority']}] {task['name']}")
            print(f"      Agent: {task['agent']} | Added: {task['added_at'][:16]}")
        if len(pending) > 10:
            print(f"   ... and {len(pending) - 10} more")
    else:
        print("\n✅ No pending tasks in queue")
    
    # Show running tasks
    running = list_tasks(status="running")
    if running:
        print(f"\n🏃 Running Tasks ({len(running)}):")
        print("-" * 60)
        for task in running:
            print(f"   • {task['name']} ({task['agent']})")
            print(f"     Started: {task.get('started_at', 'Unknown')[:16]}")
    
    print("\n" + "=" * 60)


def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        
        if cmd == "--json":
            import json
            print(json.dumps(get_queue_status(), indent=2))
        elif cmd == "--pending":
            pending = list_tasks(status="pending")
            for task in pending:
                print(f"{task['priority']} | {task['name']} | {task['agent']}")
        elif cmd == "--running":
            running = list_tasks(status="running")
            for task in running:
                print(f"{task['name']} | {task['agent']} | {task.get('started_at', '')}")
        elif cmd == "--help":
            print("Usage: queue_status.py [--json|--pending|--running|--help]")
            print("  --json     Output status as JSON")
            print("  --pending  List pending tasks only")
            print("  --running  List running tasks only")
            print("  --help     Show this help")
        else:
            print(f"Unknown option: {cmd}")
            sys.exit(1)
    else:
        print_status()


if __name__ == "__main__":
    main()
