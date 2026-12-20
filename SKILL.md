---
name: deadline-sentry
description: Work out what actually needs doing today across a pile of competition, application and project deadlines, and check each project folder for the things submissions forget. Use when asked what is due, what to do next, or whether a project is ready to submit.
---

# Deadline sentry

One tracker file holds every open commitment: a name, a deadline with its UTC offset, whether it
is already submitted, what is still missing, and what it is waiting on. The scripts do the
arithmetic and the file checks. You do the judgement and the writing.

Work from the skill folder, so the default paths resolve.

## 1. Read the tracker

```
python3 scripts/sentry.py scan --json
```

Each row gives `hours_left`, an `urgency` of `today`, `this week`, `later`, `missed` or `done`,
the `missing` list, and a one-line `next` action. Trust these numbers; do not recompute dates in
your head.

## 2. Check the folders that are close

For anything at `today` or `this week`, check the project folder before you advise:

```
python3 scripts/sentry.py check ~/projects/<name> --json
```

It reports whether the folder has a README, a licence, a `.env` that must not be committed, and a
demo link anywhere in its text files. A missing artifact is the real reason a submission slips, so
name it plainly.

## 3. Write the brief

```
python3 scripts/sentry.py brief --out today.md
```

Then read `today.md` and answer in your own words: at most three things to do today, most urgent
first, each with the exact next action and the hours left. If a commitment is blocked on something
only the person can do, say that instead of inventing a task.

## Rules

- Never claim something is submitted unless the tracker says `submitted`. The tracker is the record.
- Never invent a deadline, a prize or a status. If a date is missing, say so.
- Keep the answer short. The point is a decision, not a report.
