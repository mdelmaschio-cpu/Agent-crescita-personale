---
name: claude-cowork
description: Orchestrate multiple Claude Code instances as co-workers on a shared goal. Spawn parallel Claude workers for independent subtasks, relay context between them, and merge results. Best for large features, multi-module refactors, and divide-and-conquer coding workflows.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Coding-Agent, Claude, Anthropic, Multi-Agent, Parallel, Orchestration]
    related_skills: [claude-code, hermes-agent, codex]
---

# Claude Cowork

Run multiple [Claude Code](https://docs.anthropic.com/en/docs/claude-code) instances as coordinated co-workers orchestrated by Hermes. Each worker operates in an isolated worktree or directory; the orchestrating agent distributes tasks, relays context between workers, and merges results.

## When to Use

- A task is too large or too long for a single Claude Code session
- Independent modules/services can be implemented in parallel
- You want a dedicated worker per GitHub issue or PR
- You need a reviewer and an implementer running concurrently

## Prerequisites

- Claude Code installed: `npm install -g @anthropic-ai/claude-code`
- Authenticated: run `claude` once to log in
- Git repository available (worktrees require git)
- `pty=true` on all terminal calls — Claude Code requires a PTY

## Core Pattern: Divide and Conquer

Split the goal into independent subtasks, spawn one Claude worker per subtask, monitor all workers, then merge.

```
# 1. Create isolated worktrees (prevents file conflicts)
terminal(command="git worktree add -b cowork/api /tmp/cowork-api main", workdir="~/project")
terminal(command="git worktree add -b cowork/tests /tmp/cowork-tests main", workdir="~/project")

# 2. Launch workers in parallel (background + pty)
terminal(command="claude 'Implement a REST API for /users: CRUD endpoints, validation, OpenAPI docs. Commit when done.'", workdir="/tmp/cowork-api", background=true, pty=true)
terminal(command="claude 'Write comprehensive pytest tests for a /users REST API (assume FastAPI). Cover happy path, validation errors, and auth. Commit when done.'", workdir="/tmp/cowork-tests", background=true, pty=true)

# 3. Monitor all workers
process(action="list")
process(action="poll", session_id="<api-worker-id>")
process(action="poll", session_id="<test-worker-id>")

# 4. Read logs when complete
process(action="log", session_id="<api-worker-id>")
process(action="log", session_id="<test-worker-id>")

# 5. Merge worktrees into main
terminal(command="git merge cowork/api cowork/tests --no-edit", workdir="~/project")

# 6. Cleanup worktrees
terminal(command="git worktree remove /tmp/cowork-api && git worktree remove /tmp/cowork-tests", workdir="~/project")
```

## Pattern: Orchestrator + Workers

One Claude instance acts as lead; others do the work. Hermes relays decisions between them.

```
# Spawn lead: plans the approach, writes specs
terminal(command="claude 'Analyze the codebase and write a detailed implementation plan for adding OAuth2 to /api/auth. Output the plan to /tmp/oauth-plan.md.'", workdir="~/project", pty=true)

# Read the plan once lead finishes
read_file(path="/tmp/oauth-plan.md")

# Spawn workers based on plan
terminal(command="claude 'Implement the OAuth2 provider integration per /tmp/oauth-plan.md — backend only. Commit when done.'", workdir="/tmp/cowork-backend", background=true, pty=true)
terminal(command="claude 'Implement the OAuth2 login UI per /tmp/oauth-plan.md — frontend only. Commit when done.'", workdir="/tmp/cowork-frontend", background=true, pty=true)
```

## Pattern: Reviewer + Implementer

Pair a worker that writes code with a second that reviews and fixes it.

```
# Worker 1: implement the feature
terminal(command="claude 'Add rate limiting middleware to all API routes. Use in-memory sliding window. Commit when done.'", workdir="/tmp/cowork-impl", background=true, pty=true)

# Wait for implementation
process(action="poll", session_id="<impl-id>")

# Worker 2: review and fix
terminal(command="claude 'Review the rate limiting changes in this branch vs main. Fix any bugs, add missing tests, improve error messages. Commit when done.'", workdir="/tmp/cowork-impl", background=true, pty=true)
```

## Pattern: Issue Batch Processing

Fix multiple GitHub issues in parallel, one worker per issue.

```
# Fetch all issue branches
terminal(command="git fetch origin", workdir="~/project")

# Create worktrees for each issue
terminal(command="git worktree add -b fix/issue-101 /tmp/issue-101 main", workdir="~/project")
terminal(command="git worktree add -b fix/issue-102 /tmp/issue-102 main", workdir="~/project")
terminal(command="git worktree add -b fix/issue-103 /tmp/issue-103 main", workdir="~/project")

# Launch workers
terminal(command="claude 'Fix issue #101: <description>. Commit with message \"fix: #101 <title>\".'", workdir="/tmp/issue-101", background=true, pty=true)
terminal(command="claude 'Fix issue #102: <description>. Commit with message \"fix: #102 <title>\".'", workdir="/tmp/issue-102", background=true, pty=true)
terminal(command="claude 'Fix issue #103: <description>. Commit with message \"fix: #103 <title>\".'", workdir="/tmp/issue-103", background=true, pty=true)

# Monitor
process(action="list")

# After completion: push branches and open PRs
terminal(command="git -C /tmp/issue-101 push -u origin fix/issue-101")
terminal(command="gh pr create --repo user/repo --head fix/issue-101 --title 'fix: ...' --body 'Closes #101'")
```

## Relaying Context Between Workers

Workers don't share memory. Hermes acts as the communication bus.

```
# Read Worker A's output
process(action="log", session_id="<worker-a-id>")

# Summarize and send relevant context to Worker B
process(action="submit", session_id="<worker-b-id>", data="Worker A finished the DB schema. The users table has: id, email, hashed_password, created_at. Now update the ORM models to match.")
```

For structured handoffs, use shared files:

```
# Worker A writes spec
terminal(command="claude 'Design the DB schema for a multi-tenant SaaS app. Write SQL DDL to /tmp/schema.sql and a summary to /tmp/schema-notes.md. Then exit.'", pty=true)

# Pass spec file to Worker B
terminal(command="claude 'Read /tmp/schema.sql and /tmp/schema-notes.md. Implement SQLAlchemy ORM models matching this schema. Add Alembic migration. Commit when done.'", workdir="~/project", background=true, pty=true)
```

## Monitoring Multiple Workers

```
# List all running workers
process(action="list")

# Check a specific worker
process(action="poll", session_id="<id>")   # Is it still running?
process(action="log", session_id="<id>")    # What has it done?

# Send input if a worker is blocked waiting for a decision
process(action="submit", session_id="<id>", data="yes, proceed with that approach")

# Kill a stuck worker
process(action="kill", session_id="<id>")
```

## Key Flags

| Flag | Effect |
|------|--------|
| `claude 'prompt'` | One-shot task, exits when done |
| `claude --dangerously-skip-permissions` | Auto-approve all file changes (no prompts) |
| `claude --model <model>` | Use a specific Claude model |

## Rules

1. **Always use `pty=true`** — Claude Code hangs without a PTY
2. **Always use `background=true` for workers** — cowork sessions are long-running
3. **Isolate workers in separate worktrees or directories** — shared workdirs cause merge conflicts
4. **Hermes is the relay** — workers cannot talk to each other; pass context via `process(submit)` or shared files
5. **Monitor before acting** — call `process(poll)` or `process(log)` before sending follow-up instructions
6. **Don't kill workers for being slow** — coding tasks take time; read logs first
7. **Merge only after all workers commit** — check each worker's log confirms a commit before merging
8. **Clean up worktrees** — run `git worktree remove` and `git worktree prune` after merging
