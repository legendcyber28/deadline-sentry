# deadline sentry

An OpenClaw skill that answers one question: what do I actually have to do today?

One tracker file holds every open commitment - a name, a deadline with its offset, whether it is
already submitted, what is still missing, and what it is waiting on. The skill reads it, checks the
project folder for the things submissions forget, and answers in at most three lines.

Built for the OpenClaw Challenge: Round 2 (track: All I Want for Clawmas).

## What it does

- `scripts/sentry.py scan` - every commitment sorted by urgency, with hours left and a one-line
  next action. A commitment blocked on a person says so instead of inventing a task.
- `scripts/sentry.py check <folder>` - does the project have a README, a licence, an uncommitted
  `.env`, a demo link anywhere in its text files? Those are the reasons a submission slips.
- `scripts/sentry.py brief --out today.md` - writes the short brief the agent answers from.

## Install

Requires OpenClaw and any model (a free one is fine).

```shell
git clone https://github.com/legendcyber28/deadline-sentry
cd deadline-sentry
openclaw skills install .
openclaw agent --local -m "What do I actually need to do today? Use the deadline-sentry skill."
```

Put your own commitments in `data/commitments.json`:

```json
{
  "commitments": [
    {
      "name": "Some competition",
      "deadline": "2026-12-24T13:29:00+05:30",
      "status": "open",
      "missing": ["demo video"],
      "blocked_by": "nothing"
    }
  ]
}
```

`status` is `open` or `submitted`. `missing` and `blocked_by` are optional.

## How the work is split

The scripts do the arithmetic and the file checks, because dates are exactly where a language
model quietly gets things wrong. OpenClaw reads the skill, decides to run the scan, reads the
result, runs the folder check when something is close, writes the brief, and answers from it.

The skill's rules are in `SKILL.md`: never call something submitted unless the tracker says so,
never invent a deadline or a status, and if a commitment is blocked on something only the person
can do, say that instead of inventing a task.

## What it does not do

- It does not submit anything for you.
- It does not scrape the web for deadlines. The tracker is the record.
- The folder check is a set of small heuristics, not an audit.
- Nothing leaves your machine: the tracker is a local JSON file, the scripts use only the Python
  standard library and make no network calls, and the only outbound request is the model call
  OpenClaw makes to your provider.

## Demo

`demo/` holds the scripts that recorded the demo video: a pty capture of a real run and a renderer
that turns it into an mp4. The video is a real session with the output unedited.

## Licence

MIT
