# Pip (working title)

A to-do list where finishing tasks keeps a virtual animal alive and thriving.

> **Status:** Planning. The features and stack below are not built yet.

## The problem

To-do lists are easy to ignore. Pip gives each task a visible stake: your animal's health and home depend on you following through.

## Design principle: motivate, not punish

- There is room to miss tasks without losing everything
- Completions heal more when the animal is struggling, to rebuild momentum
- Repeatedly missed tasks pause instead of piling on damage

## MVP features

- Quick task creation (target: under 30 seconds)
- Recurring tasks: specific days, weekly, biweekly or monthly
- The animal thrives when tasks are completed
- The animal declines when tasks are missed, with a damage cap

## Game rules

| Rule | Value |
|---|---|
| Starting and maximum health | 250 |
| Missed task | -25 health |
| Completed task | +25 health |
| Completed task at 50 health or below | +38 health |
| Three straight misses of a task | 75 damage in total, then auto-pause and ask to resume |
| Completing a task | Resets its missed streak |
| Healing beyond maximum health | Becomes surplus points (up to 15 per completion) |
| Living space upgrade | 30 surplus points |

## Planned after the MVP

- Vacation mode for individual tasks
- Reminders
- Sync across phone and computer
- Task notes
- Long-term tasks, subtasks and gradual wellness drain
- Task weighting

## Planned tech stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS (installable web app) |
| Backend | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Authentication | Managed provider (Clerk or Amazon Cognito) |
| Deployment | Docker, GitHub Actions, AWS |
