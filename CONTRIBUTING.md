# Contributing

Everything (code, docs, commit messages, test names) is written in English.

Setup of the development environment: see "Development" in `README.md`.
Security issues: see `SECURITY.md`, never a public issue.

## Checks

Every commit passes:

```
ruff format --check .
ruff check .
mypy
python manage.py makemigrations --check --dry-run
python manage.py test
```

CI (`.github/workflows/ci.yml`) runs these checks on every push to `main` and every pull request, with the tests against PostgreSQL and SQLite.

## Design principles

The architecture and its invariants are in `docs/architecture.md`. A change that alters an invariant updates that file in the same commit.

- Clean code with a clear, easy-to-understand architecture. Pythonic, but not dogmatic.
- KISS: keep it small, simple and stupid. No overengineering, but the structure must match the problem.
- Follow Martin Fowler's *Refactoring*: use his smell and refactoring names when discussing code.
- Behavior lives on the class that owns the data. Avoid functions that mostly read fields of another object (Feature Envy). Pure helpers that need no domain object may stay module-level functions.
- A method has around 7 steps at most. All steps of a method are on the same abstraction level: do not mix low-level details (for example bit operations or string parsing) with high-level business logic.
- A method nests about 3 levels deep at most (loops, conditions, `with`). This is a recommendation, not a hard limit; deeper nesting is a hint to Extract Method or to move the logic to the class that owns the data.
- A method that mixes abstraction levels or has too many steps is split by Extract Method.
- Template Method special case: if a big method has step comments ("step 1 ...", "step 2 ..."), the code under each comment becomes its own method, and the big method only calls them in order (`self.read_x()`, `self.check_y()`, ...) and the step comments are removed. The extracted steps can then be unit tested alone. Do not add a class just to follow the pattern from the book. Add a class only if it makes the code easier to read or the grouping clearer.
- Names carry the meaning: functions, classes and variables are named so that comments are not needed.
- Use the terms of `docs/glossary.md` in code, docs and explanations. A new domain term is added there in the same change.
- Public by default: names get no leading `_`, because exim-notification-webui is an application and nothing outside the repo imports them. A `_` is only used for internal methods and attributes of a class. Module-level names in existing modules keep their `_` as they are.
- A class holds state and the methods that use it. Stateless helpers are module-level functions in the module of their concept; no class just as a namespace for static methods. A helper of a class's own concept may be a static method on that class (for example `NotifyClientAdminForm.generate_password`). One module per concept, not per class; packages stay flat.
- Name from the glossary first: before naming a class, function, variable or test for a domain concept, look up its term in `docs/glossary.md` and use it. If the concept has no term yet, add the term (with its code name in brackets) first, then write the code with that name.

### Overengineering rules

- No abstraction (base class, protocol, plugin mechanism) before the second real use.
- No configuration option without a current need.
- No features beyond the task. Ideas that come up go into an issue, not into the code.
- A protocol or interface is allowed at external boundaries, even with one implementation, so tests can use fakes.
- An interface or data type with an agreed later shape gets that shape now; only the implementation stays minimal. Then the later step adds a field or an implementation instead of a refactoring.

### Vision

The project vision is in `README.md` (it moves to `docs/vision.md` when it grows). Keep it in mind for design decisions. In a tie, choose the option that supports the vision, as long as it adds little complexity. Example: a separate UI is planned, so the architecture must not make that feature hard, even if the MVP has only the Django admin.

For each part of a design, ask what it buys today. Keep an extra part only if it already pays off now (for example the read-only relay role: the relay cannot change or read the app's tables, see "Relay role" in `README.md`). A part that serves only a later need is not built; it is named as a later step in an issue, and the design keeps that step easy (for example a service that applies a changed relay role password on every start).

## Documents, comments and docstrings

- Follow Parnas & Clements, "A Rational Design Process: How and Why to Fake It":
  - Show the current design as if derived rationally; no history, no
    "previously"/"now" wording. Correct documents in place when things change.
  - Each fact in one place (README, CONTRIBUTING.md, code comment); refer, don't repeat.
  - Organise as reference by the reader's question; consistent, defined terms.
  - Record the reason for a decision where it applies. Name a rejected
    alternative only where a reader would otherwise try it again; explaining
    other options needs knowledge of other systems the reader doesn't have.
- Docstrings only for public API.
- Inline comments only to explain *why*, when the reason is not visible in the code. Never comment what the code does. If the code does not show what it does, refactor it.
- Tagged comments mark open work in the code, where whoever changes that code finds it:
  - `TODO:` fix in this branch. `ruff check` fails while one is left (rule `FIX002`).
  - `FIXME:` a known bug or wrong behavior, fixed later.
  - `XXX:` a code smell, fixed later: `# XXX: <Fowler smell name>: <why it matters, what to do>`.
  - `HACK:` a deliberate hack; the comment gives the reason.
- A tagged comment is one line, because editors and grep show only the tagged line. If it does not fit one line, it is an issue, not a comment.
- A tagged comment sits above the def or line it is about. If it concerns several places, one comment sits at the central one (the class, or the module top for the whole module) and names the others. In Markdown it is `<!-- XXX: ... -->`. Whoever changes the code also updates or removes its tagged comment.

## Testing

- Every new behavior in a Django app gets a test, in the same change.
- Refactor only while tests are green, in small steps.
- Mock frameworks are fine for readable tests. Do not use them (or special tricks like patching internals) to make bad code testable. If a test needs such a trick, the architecture is missing a boundary: fix the design instead.

## Scout rule

A change leaves the code it touched cleaner than it found it, to avoid broken windows. The cleanup stays clearly smaller than the change.

- Reach: the touched function plus the logic one step above and one step below in the call stack. A changed business logic gets a test.
- A file-wide mechanical fix (formatting, convention) in a touched file is allowed. It is rare: no hunting, no chasing.
- Findings outside that reach go into an issue.

## Refactoring: Mikado method

The maintainer works with the Mikado method (Brolund/Ellnestam) when a change is blocked by other changes. Other ways of working are fine.

- Steps: try the goal, note what breaks as prerequisites, revert, then work on the prerequisites first, leaves before parents.
- The graph is a mermaid diagram in `docs/mikado/<task-name>.md`. Update it as nodes are finished. Finished graphs stay as documentation.

## Commits

Commits follow [Conventional Commits 1.0](https://www.conventionalcommits.org/en/v1.0.0/):

```
type(scope)!: subject

One sentence why the commit exists.

- topic: what; why if not obvious
```

- type: feat, fix, refactor, perf, test, docs, build, ci, chore.
- scope: optional, the area changed (for example admin, relay, compose, devcontainer).
- `!` marks a breaking change, for example a renamed environment variable.
- subject: imperative, lower case, no period.
- Reasons for the current code or config belong in code comments, not in the message.
- `Co-Authored-By` names only people. An author is responsible for the change; an AI tool cannot be, so it is not listed.

## Branches and pull requests

- Work on a branch, rebase it onto `main`, keep each commit passing the checks.
- Merge without squash, so every commit stays in the history.

## Issues

Bugs and ideas go into a GitHub issue with an existing label.

## License of contributions

Contributions are licensed under the Apache License 2.0 of the project (section 5 of `LICENSE`).
