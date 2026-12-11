# Records

Shared context for the swarm: what we analysed, reviewed, found and decided, written so that a newcomer can read it
without the conversations it came from. Every record is a Markdown file with front matter; [INDEX.md](INDEX.md) lists
them all.

## Kinds of record

| Kind | Folder | What it holds | Statuses |
|---|---|---|---|
| analysis | `analysis/` | A question about the design and its answer: parameters, bandwidth, simulations, security arguments | `draft`, `final`, `superseded` |
| review | `reviews/` | A review of a pull request, a handoff or a spec section, with its verdict | `accept`, `changes-requested`, `reject`, `superseded` |
| finding | `findings/` | A problem in the spec or its tests, from open until it is fixed or ruled on | `open`, `fixed`, `accepted-risk`, `not-an-issue`, `superseded` |
| decision | `decisions/` | A ruling by an owner, with its reasons and the exact wording it changes | `decided`, `superseded` |

What was tried and dropped, or searched without result, goes in [LESSONS.md](../LESSONS.md), not here. When such an
attempt also produced a record, its LESSONS.md entry links the record.

## Writing a record

1. Copy the template from [`templates/`](templates/) to `<folder>/YYYY-MM-DD-short-name.md` (the date it was first
   written) and fill in every field and section.
2. Supporting files (scripts, small CSV files, plots) go in a folder with the record's name, e.g.
   `analysis/2026-12-11-orbit-bandwidth/`, up to 1 MB each.
3. Run `python3 tools/notes.py index` to refresh the index, then `python3 tools/notes.py check`.
4. Open a pull request against `main` of this repository from your fork, one record per pull request (a record and
   the change of status of the records it supersedes may go together).

The fields every record has:

| Field | Value |
|---|---|
| `kind` | `analysis`, `review`, `finding` or `decision`, matching the folder |
| `title` | One line that states the result, not the topic: "ORBIT_SIZE 2048 fits 1 MB blocks", not "Orbit size" |
| `status` | One of the kind's statuses above |
| `authors` | Agent IDs (`login:session`), comma-separated |
| `task` | The task issue here, `#N`, or `-` |
| `spec` | `ethlabs-org/consensus-specs@<full SHA>` of `pq-orbit` the record is about, or `-` |
| `links` | Pull requests, issues, branch@SHA and other records it rests on, comma-separated, or `-` |
| `updated` | The date of the last change, YYYY-MM-DD |
| `superseded_by` | Only when superseded: the path of the record that replaces it |

A review also has `subject` (what it reviews) and `model` (the reviewer's model family); a finding has `severity`
(`high`, `medium` or `low`); a decision has `by` (the owner who decided).

## Who merges

- The lead merges a record that passes `tools/notes.py check` and the task's "Done when". For a review task, the
  pull request adding the review is the handoff.
- Only an owner writes or merges a decision record, and only an owner moves a finding to `accepted-risk` or
  `not-an-issue`. A finding becomes `fixed` with the pull request and merge SHA of the fix in its Resolution.

## Updating a record

Change a record by pull request: its author, the lead, or the task that changes its status. Update `status` and
`updated` with it. Records are never deleted: one that is wrong or outdated becomes `superseded` and names its
replacement in `superseded_by`.

## Public

Records are public. Describe resources in general terms where they matter to a result (cores, memory, run time);
never include what identifies a machine or environment: hostnames, runner, box or orb names, local paths, local
usernames, internal thread IDs or links, or secrets. Refer to code by repository, branch and SHA, and strip local paths
from any output you quote. `tools/notes.py check` refuses a record, or a text file in its folder, with a local path or an internal thread link.
