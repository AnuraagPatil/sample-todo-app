# sample-todo-app - web edition

The browser version of the [sample-todo-app](../) task manager. Same idea
as the Python CLI at the repository root, but as a full web UI: add tasks
with priorities, check them off, filter, and clean up completed ones.

## Tech stack

- Next.js 16 (App Router) + TypeScript
- Tailwind CSS 4 + shadcn/ui (new-york style) + Lucide icons
- Prisma ORM with SQLite (no external database server needed)
- Toast notifications for every action

## Features

- Add tasks with a priority: High / Medium / Low
- Complete tasks via checkbox (strikethrough, moves to the bottom of the list)
- Filters: All / Pending / Completed with live counts
- Delete a single task or clear all completed tasks
- Smart sorting: pending first, then by priority, then newest first
- Responsive layout (works on mobile), sticky footer, empty states, loading skeletons

## Getting started

Requirements: Node.js 20+ (or Bun) and no external services.

```bash
cd web-ui

# 1. install dependencies
npm install        # or: bun install

# 2. configure the database location
cp .env.example .env

# 3. create the SQLite database from the Prisma schema
npm run db:push    # or: bun run db:push

# 4. start the dev server
npm run dev        # http://localhost:3000
```

## API endpoints

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/tasks` | List all tasks (newest first) |
| POST | `/api/tasks` | Create a task (`{ text, priority }`) |
| PATCH | `/api/tasks/:id` | Update `done`, `text` or `priority` |
| DELETE | `/api/tasks/:id` | Delete a task |

## Project structure

```
web-ui/
├── prisma/schema.prisma      # Task model
├── src/
│   ├── app/
│   │   ├── api/tasks/        # REST API routes
│   │   ├── globals.css       # Tailwind theme
│   │   ├── layout.tsx
│   │   └── page.tsx          # the whole UI
│   ├── components/ui/        # shadcn/ui components used by the app
│   ├── hooks/use-toast.ts
│   └── lib/                  # Prisma client + cn helper
├── .env.example
└── package.json
```

## Storage

Tasks are stored in a SQLite file (see `DATABASE_URL` in `.env`, default
`db/dev.db`), created automatically by `npm run db:push`.
