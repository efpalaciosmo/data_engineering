# How to · Debug, monitor, alert and rerun

## While building
- **Debug** runs the current, unpublished canvas. Use a breakpoint (the red circle) to run up to an activity.
- Click the glasses icons on a finished activity to read its **input** (what your expressions became)
  and **output** (what the next activity can use). Most expression mistakes show up in the input.
- A pipeline parameter default helps debugging; do not let it point at production.

## After publishing
| Question | Where |
|---|---|
| what ran and what failed | Monitor → Pipeline runs |
| why it failed | the activity's error: code, message, failure type (user or system) |
| why it is slow | copy activity *details*: DIUs used, parallelism, time queued, reading, writing |
| what it cost | run → *Consumption* |
| history beyond 45 days | diagnostic settings to Log Analytics |

## Rerun
- **Rerun** repeats the whole run with the same parameters.
- **Rerun from failed activity** skips what already succeeded. Safe only if activities are idempotent.

## Alerts
Factory → Alerts → metric *Failed pipeline runs* → action group (e-mail, Teams through a Logic App or
webhook). For a message with details, add a Web or Logic App call on the pipeline's failure path.

## Errors you will meet
| Error | Usual cause |
|---|---|
| `UserErrorInvalidColumnName` | source and sink columns differ: check the mapping |
| `SqlDeniedPublicAccess`, firewall messages | network settings of the target |
| copy succeeds with 0 rows | watermark or filter expression: read the activity input |
| `ForEach` output empty | Lookup had *First row only* on |
| lookup output too large | a Lookup returns at most 5000 rows / 4 MB: page it or filter |
| expression "property ... doesn't exist" | a skipped activity has no output; use `?.` or restructure |
