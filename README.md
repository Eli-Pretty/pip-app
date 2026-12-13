# Pip (working title)

A to-do list where finishing tasks keeps a virtual animal alive and thriving.

> **Status:** In development. Game rules are being implemented as tested Python functions; the API, database and frontend are not built yet.

## The problem

To-do lists are easy to ignore. Pip gives each task a visible stake: your animal's health and home depend on you following through.

## Design principle: motivate, not punish

- There is room to miss tasks without losing everything
- Completions heal more when the animal is struggling, to rebuild momentum
- Repeatedly missed tasks pause instead of piling on damage
- The animal never dies or resets; at zero health it is simply in peril

## MVP features

- Quick task creation (target: under 30 seconds)
- Recurring tasks: specific days, weekly, biweekly or monthly
- The animal thrives when tasks are completed
- The animal declines when tasks are missed, with a damage cap
- Surplus completions improve the animal's living space, with a daily reward cap

## Game rules

| Rule | Value |
|---|---|
| Starting and maximum health | 250 |
| Missed task | -25 health |
| Completed task | +25 health |
| Completed task at 50 health or below | +38 health |
| Three straight misses of a task | Task auto-pauses; user chooses to resume, shrink or remove |
| Completing a task | Resets its missed streak (does not unpause it) |
| Late completion | Still heals, earns no surplus |
| Healing beyond maximum health | Becomes surplus, up to 5 points per completion |
| Daily surplus cap | Only the first 7 completions each day earn surplus; healing is uncapped |
| Living space upgrade | 30 surplus points |
| Zero health | Pet stays at 0 in peril; it never dies or resets |

## Design decisions

- **Motivate, not punish:** misses are capped at 3 per task, healing is boosted when the pet is low, and nothing is lost permanently.
- **Anti-spam:** surplus is small (5 points) and limited to 7 completions a day, so trivial tasks earn almost nothing, while healing stays uncapped.
- **Lazy damage:** missed occurrences are processed when the user opens the app, and each is marked `impacted` so damage is never applied twice.
- **Time zones:** each user has a time zone, and due dates are plain dates compared against the user's local "today".
- **Pure game logic:** the rules are plain Python functions with unit tests, separate from the API and database.

## Data model (planned)

| Table | Fields |
|---|---|
| User | id, username, timezone (plus password hash if not using an auth provider) |
| Pet | id, user_id, health, surplus_points, upgrade_level |
| Task | id, user_id, title, recurrence, missed_streak, paused |
| TaskOccurrence | id, task_id, due_date, completed_at, impacted |

One user has one pet and many tasks. One task has many occurrences. An occurrence is missed when `completed_at` is empty and `due_date` is before the user's local today.

## Planned after the MVP

- Vacation mode for individual tasks
- Reminders
- Sync across phone and computer
- Task notes
- Long-term tasks, subtasks and gradual wellness drain
- Task weighting
- Due times

## Planned tech stack

| Layer | Technology |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind CSS (installable web app) |
| Backend | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Authentication | Managed provider (Clerk or Amazon Cognito) |
| Testing and CI | pytest, GitHub Actions |
| Deployment | Docker, AWS |
