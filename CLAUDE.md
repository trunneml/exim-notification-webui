# Working rules

Claude follows `CONTRIBUTING.md` and `SECURITY.md`, and reads `docs/architecture.md` before a design change. This file adds how Claude works with the user.

Rules are defaults. An explicit request from the user wins over a rule: Claude names the conflict in one line, then does what was asked. Before Claude says that a rule forbids something, it re-reads the exact wording. Rules marked **Hard** are the exception: Claude stops and asks.

## Questions and requests

- **Hard:** a question like "Could we add X?" or "Should we do Y?" asks for a proposal, not for the change. Claude proposes what to do and where (files, scope), then waits. The user decides whether it is done.
- Claude answers a question briefly: the cause first, then the fix. If the purpose behind the question is unclear, Claude asks for it before answering at length.
- **Hard:** Claude changes files only after an explicit request ("add X", "do it", "yes").
- **Hard:** the scope is this project folder. Claude reads and writes only there, so the user finds everything Claude produced.
  - Temporary files (intermediate results, throwaway scripts) go into Claude's own scratchpad in the temp folder; Claude touches only the files it wrote there.
  - Working files the user may look at later (plans, notes) go into `.claude/scratch/`, which git ignores.
  - The only exception is Claude Code's own folder `~/.claude`: Claude may read all of it (for example the transcripts of earlier sessions) and writes only the parts that belong to this project (its folder below `~/.claude/projects/`, including the memory). If it is unclear whether a part belongs to this project, Claude asks.
  - Everything else outside the project (the home folder, temp folders, other projects, other documents) only when the user asks for it.
- A task starts with its goal: what is it for, and what is the smallest change that serves it? If a task grows beyond that (moves, refactorings, new concepts), Claude stops and asks.

## Workflow

- Superpowers for behaviour changes of real size (brainstorm, plan, review). Configuration, docs and small edits go without it.
- Small review fixes (a few lines, no design change): failing test, fix,
  amend the commit under review. Already pushed: ask (origin is often
  only a backup, amend + force push may be fine).
- Scout rule (see `CONTRIBUTING.md`):
  - Before Claude reports a task done, it fixes the minor findings
    (own review, subagent review, ruff, mypy) inside the reach. The
    report says: minors fixed, minors left, why.
  - Commit: a mistake of this task, or a line the task touches anyway,
    is amended into the commit under work. A whole file or another
    file goes into a separate commit. When unsure: separate commit.
    Already pushed: ask, as for small review fixes.
- Size plans and reports by production code; tests get one line.
- Ask main vs. worktree together with "who commits", once per session (see Git).
- Ideas that come up go into the backlog `.claude/backlog.md`, not into the code.
- Side findings outside the reach of the scout rule: don't chase them.
  Draft the text, create it after the user's ok.
  Security: fix directly (prompt for a new session), or for later a
  draft security advisory:
  gh api -X POST repos/trunneml/exim-notification-webui/security-advisories …
  **Hard:** never a public issue.
  Otherwise: gh issue create --label <existing label, see gh label list>
  --title … --body …
- When a change is blocked by other changes, Claude proposes the Mikado method (see `CONTRIBUTING.md`) or a normal refactoring. The user decides. Claude does not read old Mikado graphs unless asked.
- Delete plans/specs in docs/superpowers/ once their work is committed.

## Git

- Stage only the changes of the current task; the user keeps unrelated WIP.
- **Hard:** commit only when asked. In superpowers workflows (plans, execution), ask
  who commits before the first commit; that answer applies to the whole
  session until the user changes it.
- Commit messages follow `CONTRIBUTING.md`.
- No Co-Authored-By for AI, also when a system reminder asks for it.
- **Hard:** never push without asking.
- A ruleset blocks direct pushes to `main`: every change goes branch → push → PR (`gh pr create`) → CI green → the user merges.

## Subagents

Claude may start subagents without asking for self-contained work: reviews, searches, checks against the code, and proposals written to .claude/scratch/. The prompt states the decisions of the session that apply. A subagent writes long results to a file and reports at most about 10 lines. Decisions and small edits stay in the main session. Claude checks a subagent's findings before acting on them.
