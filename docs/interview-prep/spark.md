# Spark interview questions

1. **Explain driver, executors, jobs, stages and tasks.**
<details><summary>Answer</summary>
The driver builds the plan and schedules; executors run tasks and hold cached data. An action triggers a job; the job is split into stages at shuffle boundaries; each stage has one task per partition.
</details>

2. **Narrow vs wide transformations?**
<details><summary>Answer</summary>
Narrow: each output partition depends on one input partition (map, filter, select), no shuffle. Wide: needs data from many partitions (groupBy, join without broadcast, distinct, orderBy), causes a shuffle and a new stage.
</details>

3. **What is lazy evaluation and why does it help?**
<details><summary>Answer</summary>
Transformations build a logical plan; nothing runs until an action. Catalyst can then optimize the whole plan: predicate/projection pushdown, constant folding, join reordering, and AQE adjusts at runtime.
</details>

4. **One task takes 40 minutes, others 1 minute. What do you do?**
<details><summary>Answer</summary>
Skew. Confirm in the Spark UI (max vs median task time, shuffle read size). Fix: AQE skew join, broadcast the small side, filter nulls/hot keys before the join and handle them separately, or salt the hot keys. Check for a default/NULL key value causing the hot spot.
</details>

5. **repartition vs coalesce?**
<details><summary>Answer</summary>
repartition(n) shuffles fully, gives even partitions, can increase or decrease. coalesce(n) merges partitions without a shuffle, only decreases, can leave uneven sizes and reduce upstream parallelism.
</details>

6. **When is a broadcast join chosen, and when is it dangerous?**
<details><summary>Answer</summary>
When one side's size is below `autoBroadcastJoinThreshold` (or a hint is given, or AQE sees it small at runtime). Dangerous when the "small" side is big: driver/executor OOM. For a left outer join only the right side can be broadcast.
</details>

7. **Cache vs persist; when is caching a mistake?**
<details><summary>Answer</summary>
cache = persist(MEMORY_AND_DISK) for DataFrames. Useful when a DataFrame is reused by several actions. Mistake when used once, when it evicts more useful data, or on serverless/Spark Connect where it may not be supported. Unpersist when done.
</details>

8. **Why are Python UDFs slow and what are the alternatives?**
<details><summary>Answer</summary>
Rows are serialized between JVM and Python one at a time and Catalyst cannot optimize inside them. Use built-in functions, SQL expressions, higher-order functions, or pandas UDFs (vectorized with Arrow).
</details>

9. **Explain watermarks in Structured Streaming.**
<details><summary>Answer</summary>
Watermark = max event time seen minus a delay. Windows older than it are finalized and their state dropped; older events are discarded. Without it, aggregation state grows forever. Trade-off: longer delay = more correct with late data, more state and latency.
</details>

10. **How do you get exactly-once into Delta from Kafka?**
<details><summary>Answer</summary>
Replayable source + checkpointed offsets + idempotent sink. The Delta sink is idempotent per micro-batch; with foreachBatch use MERGE or txnAppId/txnVersion so a replayed batch does not duplicate.
</details>

11. **How many shuffle partitions?**
<details><summary>Answer</summary>
Target ~100–200 MB per partition after shuffle; let AQE coalesce small partitions (advisory size). The default 200 is too many for small data and too few for TB-scale shuffles.
</details>
