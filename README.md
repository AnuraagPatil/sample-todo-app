# sample-todo-app

A tiny task manager in two editions, created as a sample project to
demonstrate building a small app and pushing it to GitHub:

1. **CLI edition** (Python) - lives at the repository root
2. **Web edition** (Next.js + Prisma) - lives in [`web-ui/`](./web-ui)

Both manage the same kind of data: tasks with low / medium / high
priorities that can be completed and removed.

## CLI edition

A tiny command-line task manager written in Python.

### Features

- Add tasks with an optional priority (`low`, `medium`, `high`)
- List pending tasks, or everything with `--all`
- Mark tasks as completed (`done ID`)
- Remove a single task (`remove ID`) or wipe completed ones (`clear`)
- Tasks persist in a plain `tasks.json` file next to the script

### Requirements

- Python 3.8+ (standard library only, no third-party packages)

### Usage

```bash
# add tasks
python todo.py add "Buy milk" --priority high
python todo.py add "Read one chapter of a book"

# see what is pending
python todo.py list

# see everything, including completed tasks
python todo.py list --all

# complete, remove or clean up
python todo.py done 2
python todo.py remove 1
python todo.py clear
```

Example session:

```text
$ python todo.py add "Buy milk" --priority high
Added task 1: Buy milk (priority: high)
$ python todo.py add "Read one chapter of a book"
Added task 2: Read one chapter of a book (priority: medium)
$ python todo.py done 2
Completed task 2: Read one chapter of a book
$ python todo.py list
     1. [!!] Buy milk

1 pending task(s). Use 'python todo.py list --all' to see completed ones.
```

### Storage

Tasks are saved to `tasks.json`, created automatically on first use.
Use `--file path/to/other.json` to keep several independent task lists.

## Web edition

The same task manager as a browser app: add tasks with priorities, check
them off, filter by All / Pending / Completed, and clear completed ones -
with toast notifications, loading skeletons and a responsive layout.

### Quick start

```bash
cd web-ui
npm install          # or: bun install
cp .env.example .env
npm run db:push      # creates the SQLite database via Prisma
npm run dev          # http://localhost:3000
```

See [`web-ui/README.md`](./web-ui/README.md) for the full documentation:
tech stack, API endpoints and project structure.

## Project structure

```
sample-todo-app/
├── todo.py            # CLI edition - the whole app, a single script
├── web-ui/            # Web edition - Next.js 16 + TypeScript + Prisma
│   ├── prisma/        #   Task model (SQLite)
│   └── src/           #   App Router UI + REST API routes
└── README.md          # this file
```

## License

Sample project - use it however you like.
