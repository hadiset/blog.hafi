---
title: "Blind SQL Injection: Reading a Password One Bit at a Time"
author: "Hafi"
publish_date: 2026-12-31
category: "Security"
tags: ["sql injection", "burp suite", "security"]
description: "My notes on blind SQL injection: reading one true/false signal to confirm a table, find a password's length, and extract it with Burp Intruder."
image: "/images/blind-sql-injection/blind-sql-injection-cover.webp"
imageAlt: "Two TrackingId payloads: '1'='1' shows the Welcome back message and is true, '1'='2' hides it and is false"
draft: false
featured: false
---

In my [last post on UNION attacks](/blog/sql-injection-union-attack-basics/), the stolen data came back on the page, where I could read it. This post is about what to do when it doesn't. The query still runs, but nothing from it is ever shown.

These are my notes from the PortSwigger lab "Blind SQL injection with conditional responses". I did it two ways: by hand in the browser to understand the idea, and then with Burp Suite once I got tired of editing a cookie by hand 720 times.

> **A note before you read on.** This is a learning write-up, and I ran every example in PortSwigger's own lab environment. SQL injection against a site you don't own is illegal, even "just to look". Only practise on labs built for it, such as the Web Security Academy, or on a system you have written permission to test.

---

## Why Blind Injection Needs a Different Approach

The shop sets a `TrackingId` cookie, and the server runs a query with it to count visits. The result of that query never appears on the page. But there is a side effect: when the query succeeds and the tracking row is found, the page shows a **"Welcome back"** message. When it doesn't, the message is gone.

That one visible difference is the whole attack. I can't read the database directly, but I can ask it **yes/no questions** and watch the message. A true condition keeps "Welcome back"; a false one removes it.

So the plan is to turn "what is the password" into a long list of yes/no questions, each one narrowing the answer by a single character.

---

## The Signal: One Boolean at a Time

First I confirmed the parameter is injectable, editing the cookie right in the browser's DevTools (Application → Cookies), then reloading. Say the original value is `xyz`.

A condition that is always true:

```text
TrackingId=xyz' AND '1'='1
```

The page shows "Welcome back". Now a condition that is always false:

```text
TrackingId=xyz' AND '1'='2
```

The message disappears. The closing `'` matters: the original value is inside a string, so I close it, add my `AND`, and leave a dangling `'` that pairs with the quote already in the query.

With the signal working, I asked real questions. Is there a table called `users`?

```text
TrackingId=xyz' AND (SELECT 'a' FROM users LIMIT 1)='a
```

"Welcome back" came back, so the table exists. Is there an `administrator` user?

```text
TrackingId=xyz' AND (SELECT 'a' FROM users WHERE username='administrator')='a
```

True again. The subquery returns a row only if that user exists, so the message itself is the answer.

---

## Finding the Password Length

Before extracting the password, I need to know how long it is. `LENGTH()` plus a comparison turns that into yes/no questions:

```text
TrackingId=xyz' AND (SELECT 'a' FROM users WHERE username='administrator' AND LENGTH(password)>1)='a
```

True. The password is longer than one character. Then `>2`, `>3`, and so on. This is short enough to do by hand in **Burp Repeater**, which resends one request at a time so I don't touch the cookie in the browser again.

The moment the answer flips to false, the length is found. When I sent `LENGTH(password)>20`, "Welcome back" disappeared: the subquery matched no row, so the condition was no longer true. The password is **20 characters**.

---

## Extracting Each Character

Twenty positions, each with 36 possible values (`a-z` and `0-9`), is 720 questions. That is where Burp Intruder earns its place. I sent the request to Intruder and built the condition around `SUBSTRING()`, which pulls one character from the password:

```text
TrackingId=xyz' AND (SELECT SUBSTRING(password,§1§,1) FROM users WHERE username='administrator')='§a§
```

The two `§` markers are payload positions. I used the **Cluster bomb** attack type, which tries every combination of the two:

- **Position 1** — the character offset, a number from `1` to `20`.
- **Position 2** — the guessed character, each value in `a-z0-9`.

One attack then asks every question: *is the character at position X equal to Y?* With Sniper you would run the attack once per offset and change the number by hand; Cluster bomb covers all 20 offsets in a single run.

### Payloads

- **Payload set 1** (the offset): type **Numbers**, from `1` to `20`, step `1`.
- **Payload set 2** (the character): type **Simple list**, added with "Add from list → a-z" and "0-9".

### Telling the true ones apart

The responses look almost identical, so I let Burp flag the winners. In **Settings → Grep - Match**, I cleared the default list and added one line: `Welcome back`. Now any response containing that phrase gets a tick.

---

## Reading the Results

After **Start attack**, most rows look the same and one stands out per offset. Two columns tell the story:

- The **Welcome back** column shows `1` on the rows where the condition was true.
- The **Length** column is a shortcut for the same thing: the true rows are a little longer because they carry the extra message. In my run the winners were **11654** bytes and everything else was **11593**.

Sorting by Length groups the 36 winning rows together, exactly one per offset. Each winner reads as **Payload 1 = position, Payload 2 = character**:

```text
position 1 → first letter
position 2 → second letter
...
position 20 → last letter
```

Put the characters in order of their position and that is the password. One small trap at the end: when typing it into the login form, watch for look-alikes such as zero `0` versus the letter `o`, and the digit `1` versus the letter `l`.

### About the speed

Intruder in the Community edition is deliberately throttled, roughly two seconds per request and slowing further over time. At 720 requests that is around 25 minutes. Once all 20 offsets have a winner, there is no need to wait for the rest, so I stopped the attack early.

---

## Pitfalls That Cost Me Time

| Symptom | Cause | Fix |
|---|---|---|
| Every guess fails, even obvious ones | The base condition is already false | Keep the real `TrackingId` value, and close its string with `'` before `AND` |
| "Welcome back" never appears | Username was typed `Administrator` | Strings are case-sensitive; use `administrator` |
| Payload seems to break the query | Spaces in the cookie got mangled | Replace each space with the SQL comment `/**/` |
| Length check never turns false | Comparing the wrong way | Use `LENGTH(password)>N` and raise `N` until it flips |

---

## Preventing It in Code

Blind injection is slower to pull off, but it reaches the same data, and it leaves almost nothing in the logs because every request returns a normal `200`. The defence is the same as for any injection: never let input become part of the SQL.

- **Parameterized queries** are the real fix. The value is sent apart from the query, so `xyz' AND '1'='1` is just an odd tracking id that matches nothing.
- In Laravel, lean on **Eloquent** and the **query builder**, and be careful with `DB::raw()` and `whereRaw()` when they carry user input.
- Give the application database account only the privileges it needs, so one hole doesn't expose every table.
- Don't render raw database errors to the user.

---

## Final Thoughts

The idea that stuck with me is that a password is just a number of bits, and a single reliable true/false signal is enough to read all of them, given patience or a tool. The steps I'll reuse:

1. Find one condition whose true/false result changes the page.
2. Confirm the table and the row with `SELECT 'a' ... = 'a'`.
3. Pin the length with `LENGTH(password)>N`.
4. Walk each position with `SUBSTRING()` in Intruder, grepping for the tell.

Next I want to try the version where there is no visible difference at all, and the only signal left is how long the response takes. If you've done that one, I'd be glad to [hear how you approached it](mailto:work@hadiset.com).
