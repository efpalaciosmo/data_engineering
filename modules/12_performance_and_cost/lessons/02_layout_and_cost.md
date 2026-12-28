# Lesson 2 · Table layout and cost

**Time:** 2.5 h · **You will be able to:** choose partitioning or clustering, and express an optimisation in money.

---

## 1. Why this matters

The fastest work is the work not done, and every managed platform sends a bill. "How did you reduce
cost?" separates senior answers from junior ones.

## 2. The idea

```text
cost = how long  x  how much compute  x  price per unit
       └ layout and code ┘ └ sizing ┘   └ compute type ┘
```

## 3. Step by step

### 3.1 Partitioning or clustering
| | `PARTITIONED BY` | liquid clustering `CLUSTER BY` |
|---|---|---|
| good for | very large tables filtered by a low cardinality column, usually a date | almost everything else, high cardinality included |
| rule of thumb | at least about 1 GB per partition | choose the columns you filter and join on |
| changing your mind | rewrite the table | alter the keys; new and optimised data follows |

Over-partitioning is a leading cause of the small files problem. `OPTIMIZE` compacts; `VACUUM` removes
old files ([module 05 lesson 4](../../05_delta_lake/lessons/04_performance_and_maintenance.md)).

### 3.2 Databricks: what you pay
**DBUs × price per DBU** (which depends on the compute type and tier), plus the Azure virtual machines
for classic compute (serverless includes them).

| Lever | Effect |
|---|---|
| job compute or serverless jobs, not all-purpose, for scheduled work | cheaper rate, no idle |
| auto-termination | stops paying for nothing |
| right size, then autoscaling | measure CPU, memory, spill before adding nodes |
| Photon | faster SQL and DataFrame work at a higher rate: measure the total |
| compute policies and tags | limits and attribution |

```sql
SELECT u.usage_date, u.sku_name, u.usage_metadata.job_id,
       sum(u.usage_quantity * p.pricing.default) AS list_usd
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.usage_date >= current_date() - INTERVAL 30 DAYS
GROUP BY ALL ORDER BY list_usd DESC LIMIT 20;
```

### 3.3 Fabric: what you pay
A **capacity** (an F SKU) per hour, whether used or not. All workloads draw **capacity units** from it;
background use is smoothed over time, and sustained overuse leads to **throttling**. Watch the Capacity
Metrics app; pause or resize capacities; avoid always-on streams you do not need.

### 3.4 Data Factory: what you pay
Activity runs, copy duration × data integration units, and data flow cluster time. Many tiny activities
and oversized copies are the usual waste.

### 3.5 Say it in numbers
"The nightly job went from 40 to 12 minutes on the same 8 workers: 70% less compute time, about
224 node-hours a month saved." Compute it: (40 − 12) / 60 × 8 × 60 runs. Then multiply by your rate.

## 4. Common mistakes
| Mistake | Fix |
|---|---|
| adding nodes to a skewed job | fix the skew; one task sets the time |
| partitioning by id or timestamp | cluster instead |
| tuning a job that runs once a month | rank by total cost first |
| comparing runtimes but not prices | cost = time × size × rate |
| always-on clusters for an hourly batch | trigger, run, stop |

## 5. Recap
- Lay data out for the filters you have; rank jobs by cost; measure before and after.

## 6. Check yourself
1. A 50 GB table is filtered by `customer_id`. Partition or cluster?
2. Halving runtime by doubling the cluster: what happened to cost?

<details><summary>Answers</summary>

1. Cluster: high cardinality, and far too small to partition by it.
2. Roughly unchanged (on the same rate). You bought latency, not savings.
</details>

## 7. Practice
`write_with_target_files` in [the exercises](../exercises/perf.py). Then price one of your project runs.
