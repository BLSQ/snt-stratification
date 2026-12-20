# Handoff: `<tag>`, `<CC>`, `<INSTANCE>`

Template for the `release` skill, "Fresh sessions". The agent writes it to
`ignore/<tag>_verification/<CC>/<INSTANCE>/handoff.md`, beside `report.md`, for the next session, and
**rewrites it whole each time**: one page, only what is true now. Results, run IDs of finished steps and
parameters are in the report: don't repeat them. No tokens and no data values. It stays on this computer.

**Written:** (date and time, UTC) · **Jira:** `<key>` · **Report:** `report.md`, up to date: yes / no

## Where we are

- **Done:** (the last step finished, e.g. "3.11, pipelines 1–11, all compared")
- **Next:** (the exact next step, and who does it)
- **Waiting for the maintainer:** (one line, or "nothing")

## Running now

The waiting script stopped with the last session: start it again with these IDs.

| Step | Reference run | Candidate run | Label |
|---|---|---|---|
| | | | |

(Or: "no run in progress".) Files or a server waited for: (or "none")

## Open questions

(Numbered, each with what depends on the answer. Or "none".)

## Pipeline IDs

| Pipeline | Reference | Candidate |
|---|---|---|
| (only those still to run) | | |

## Facts not to find out again

- Reference code: `snt_development@<sha>`, in `~/snt-release-work/snt_development-<sha>`. Release: in
  `~/snt-release-work/<tag>`.
- (Causes already explained, workarounds in use, things tried that don't work.)
