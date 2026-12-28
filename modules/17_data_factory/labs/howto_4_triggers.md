# How to · Schedule pipelines and react to events

| Trigger | Use | Notes |
|---|---|---|
| schedule | every day at 05:00 | one trigger can start many pipelines; set the time zone |
| tumbling window | one run per time slice, with backfill | retries, dependencies, `@trigger().outputs.windowStartTime` |
| storage events | a blob is created or deleted | needs Event Grid; filter by path prefix and suffix |
| custom events | your application publishes to an Event Grid topic | |

## Steps
1. Pipeline → **Add trigger** → New/Edit.
2. Pass values as parameters: `@trigger().scheduledTime`, `@trigger().outputs.windowStartTime`,
   `@triggerBody().fileName`. Never use `utcNow()` for the period to load: a rerun would load another
   period.
3. **Publish.** A new or edited trigger is inactive until published and started.

## Backfill
Create a tumbling window trigger with a start date in the past: it runs one window per slice.
Limit its concurrency so the source survives, and make each window's load replace its own slice.

## In deployments
Stop triggers before deploying a factory template and start them afterwards, or a run can start
against half deployed objects.
