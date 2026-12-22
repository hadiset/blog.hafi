---
title: "Analyzing Slow Queries in a Laravel and PostgreSQL App with Pulse"
author: "Hafi"
publish_date: 2026-12-22
category: "Laravel"
tags: ["laravel", "postgresql", "performance"]
description: "How I traced a slow search in a production Laravel app with Pulse and EXPLAIN ANALYZE, and cut the query from 874 ms to 29 ms."
image: "/images/slow-query/slow-query-cover.webp"
imageAlt: "Terminal comparing the same PostgreSQL query: 874 ms with JIT on and 29 ms with JIT off"
draft: false
featured: false
---

Typing in a search box should not take three seconds. In an order management system I maintain, it did, and the billing page, dashboard, and finance report felt slow too. The confusing part was the size of the data: the main table had only about 13,500 rows.

This post walks through how I found the cause, using Laravel Pulse to locate the slow queries and `EXPLAIN ANALYZE` to understand them. The numbers come from a real production app. Its queries are simplified here.

---

## Why I Start with Monitoring Data

When an app feels slow, it is tempting to guess. The server is small (1 CPU core and about 1 GB of RAM, running PostgreSQL 16), so blaming the hardware would have been easy. Adding a few indexes and hoping for the best would have been easy too.

The problem with guessing is that you can't tell whether a change helped. I wanted two things first: a list of what was actually slow, and a baseline to compare against later.

---

## Recording Slow Queries with Laravel Pulse

[Laravel Pulse](https://laravel.com/docs/pulse) records slow requests, slow jobs, and slow queries, then stores them in your own database. If you don't have it yet, install it with:

```bash
composer require laravel/pulse
php artisan vendor:publish --provider="Laravel\Pulse\PulseServiceProvider"
php artisan migrate
```

By default, Pulse treats a query as slow after 1,000 ms. I lowered that to 500 ms in `.env`, because a page often runs several queries:

```bash
PULSE_SLOW_QUERIES_THRESHOLD=500
```

The app also uses Livewire, so I added a small custom recorder that logs Livewire actions slower than one second. That tells me which user action was slow, while the query recorder tells me why.

### Reading the Data Directly

The `/pulse` dashboard is good for a quick look. For an investigation, I prefer to query the `pulse_entries` table myself:

```sql
select key::json->>1 as location,
       left(key::json->>0, 60) as query,
       count(*) as times,
       round(avg(value)) as avg_ms,
       max(value) as max_ms
from pulse_entries
where type = 'slow_query'
group by key
order by sum(value) desc
limit 10;
```

For slow queries, `key` holds the SQL and the line of code that ran it, and `value` is the duration in milliseconds. Pulse stores the SQL with `?` placeholders, so the bound values are not exposed.

The important part is `order by sum(value)`. Sorting by **total time** shows where users lose the most time overall. Sorting by the slowest single query can send you after something that ran once.

### What the Data Showed

These were the slowest Livewire actions over about a week:

| Action | Times | Average | Slowest |
|---|---:|---:|---:|
| Search on the batch page | 555 | 3.2 s | 11.8 s |
| Filter on the billing page | 66 | 3.8 s | 18.0 s |
| Filter on the warehouse queue | 58 | 2.7 s | 7.6 s |
| Filter on the finance report | 10 | 28.0 s | 44.8 s |

The finance report was the slowest, but batch search affected people far more often. The slow queries also had something in common: almost all of them ran a subquery on `orders` for each batch, using `orders.batch_id = order_batches.id`.

---

## Ruling Out the Usual Suspects

Before opening the query plan, I checked the common explanations:

- **Too much data?** `pg_stat_user_tables` showed about 13,500 orders and 2,800 batches, which is small.
- **Overloaded server?** `free -m` and the container stats showed tight memory, but the CPU was almost idle.
- **Missing index?** `pg_indexes` showed that `orders.batch_id` had **no index**.

The missing index looked like the answer. It is also an easy mistake to make in this stack: PostgreSQL does not index foreign keys automatically, and Laravel's `constrained()` only adds the constraint.

Still, the numbers didn't add up. Even without an index, reading 13,500 rows should take milliseconds, not three seconds. If I had stopped here, I would have fixed part of the problem without understanding it.

---

## Reading the Plan with EXPLAIN ANALYZE

`EXPLAIN ANALYZE` runs the query and shows what PostgreSQL did. Because it really executes the statement, be careful with anything other than a `SELECT`. Here is a simplified version of the batch search:

```sql
explain analyze
select count(*) from order_batches
where code ilike '%1234%'
   or exists (
       select * from orders
       where orders.batch_id = order_batches.id
         and tracking_number ilike '%1234%'
   );
```

And this is the production plan, trimmed to the parts that matter:

```text
Aggregate  (cost=3311622.97..3311622.98 rows=1)  (actual rows=1)
  ->  Seq Scan on order_batches  (cost=0.00..3311617.79)  (actual rows=7)
        SubPlan 2
          ->  Seq Scan on orders  (cost=0.00..1157.74)  (actual rows=8)
JIT:
  Functions: 31
  Options: Inlining true, Optimization true, Expressions true, Deforming true
Execution Time: 1389.730 ms
```

Two things stood out:

- **The estimated cost was 3.3 million**, yet the actual work was one pass over two small tables.
- **There was a `JIT` block at the bottom.** PostgreSQL had compiled 31 functions to run this one query.

### Why JIT Turned On

JIT (just-in-time compilation) turns parts of a query into machine code. It can help long analytical queries, but compiling takes time too. Think of it as building a machine to cut a single piece of paper: the cut is fast, but you spent all your time building the machine.

PostgreSQL [decides whether to use JIT](https://www.postgresql.org/docs/16/jit-decision.html) from the **estimated** cost, before it knows how much work the query really needs. JIT starts above a cost of 100,000, and the more expensive optimizations start above 500,000.

![Estimated cost of the search query compared with the PostgreSQL JIT thresholds: 3.3 million before the index, 52 thousand after it](/images/slow-query/jit-cost-thresholds.webp)

This is where the missing index comes back. Without it, the planner assumed it might have to scan `orders` once for every batch, and 2,800 scans add up to millions. That inflated estimate passed every threshold, so PostgreSQL ran the full compilation on a single CPU core.

---

## Proving It by Changing One Thing

A `JIT` block in the plan is a clue, not proof. To confirm it, I ran the same query twice in one `psql` session and changed only the `jit` setting:

```sql
\timing on

select count(*) from order_batches where ...;  -- JIT on

set jit = off;  -- only affects this session

select count(*) from order_batches where ...;  -- JIT off
```

| Test | JIT on | JIT off |
|---|---:|---:|
| `EXPLAIN ANALYZE` execution time | 1,389.7 ms | 86.7 ms |
| Plain query, measured with `\timing` | **873.8 ms** | **28.7 ms** |

The data, the plan, and the estimated cost were the same in both runs. The plain query was about **30 times faster** with JIT off, so most of the time went to compilation, not to reading data.

> Change one thing, keep everything else the same, and measure again.

---

## Fixing the Symptom and the Cause

### 1. Turn Off JIT for This Database

The app runs many short queries on one CPU core, so JIT has little to offer here. I turned it off for this database only:

```sql
alter database your_database set jit = off;

-- to undo it:
alter database your_database reset jit;
```

It applies to new connections and needs no PostgreSQL restart. Other databases on the same server are not affected. If your app runs heavy analytical queries on a bigger server, measure first, because JIT may be worth keeping.

### 2. Add the Missing Index

Turning off JIT gave the quick win, but the bad estimate was still there. The index fixes that:

```php
Schema::table('orders', function (Blueprint $table) {
    $table->index('batch_id');
});
```

On this small table, the migration took 290 ms. Creating an index this way blocks writes to the table while it builds, so on a large table, look into `CREATE INDEX CONCURRENTLY`.

With the index, the estimated cost dropped from **3,311,622 to 51,856**, below the JIT threshold. Execution time with JIT already off also went from 86.7 ms to 44.4 ms.

I found many other foreign keys without an index, but I did not index them all. Every index makes writes a little slower, so each one should be justified by a query plan.

---

## Results in Production

Pulse had the baseline, so I could compare the same metrics before and after. The periods differ in length, so I used the number of slow records per 100 sampled requests:

![Slow records per 100 sampled requests before, right after, and two weeks after the fix, for queries, Livewire actions, and page requests](/images/slow-query/pulse-before-after.webp)

| Slow queries | Before | Right after | Two weeks later |
|---|---:|---:|---:|
| Average | 2,775 ms | 867 ms | 1,436 ms |
| Slowest | 44.3 s | 5.7 s | 11.2 s |

Pulse samples only 10% of normal requests in this app but records every slow one. The ratios are useful for comparing periods, but they are not the real percentage of slow requests.

Slow queries fell from 23.9 to 9.9 and stayed close to that, at 10.8, two weeks later. Slow batch searches went from 555 in the first period to 37 in the last one.

Not everything improved. Slow page requests rose slightly, from 5.6 to 8.1. Slow Livewire actions climbed back up to 20.9, and Pulse shows a different cause: the billing page recalculates its whole list every time someone returns from a detail page. That is the next thing to fix.

The estimated cost of the search query has also grown to 74,296 as more orders came in. It may cross the JIT threshold again one day, which is why I'm keeping JIT off even with the index in place.

---

## Final Thoughts

The steps I'll reuse next time are simple:

1. Use Pulse to find what costs users the most **total time**.
2. Ask whether the duration makes sense for the amount of data.
3. Read `EXPLAIN ANALYZE` all the way to the bottom.
4. Prove the cause by changing one thing.
5. Compare the same metrics before and after, then check again later.

The second step made the biggest difference. "Add an index" was a correct answer, but it didn't explain why 13,500 rows took three seconds. Following that question led me to the real cause.

If you run Laravel and PostgreSQL on a small server, look for a `JIT` block in your slowest query plans. If you have dealt with something similar, I'd be happy to [hear how you solved it](mailto:work@hadiset.com).
