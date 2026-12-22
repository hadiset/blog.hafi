---
title: "Making Page Navigation Faster on My Astro Site"
author: "Hafi"
publish_date: 2026-12-23
category: "Performance"
tags: ["astro", "performance", "speculation rules"]
description: "How I found a hidden redirect behind every click on my Astro site, removed it, and used the Speculation Rules API to prepare pages before they open."
image: "/images/faster-navigation/faster-navigation-cover.webp"
imageAlt: "Terminal showing the time from click to first paint: 454 ms before and 279 ms after"
draft: false
featured: false
---

My site scores 100 on PageSpeed Insights, but moving between pages still felt a little slow. I could see a short pause after each click, and I wanted navigation to feel as if nothing was loading at all.

PageSpeed measures how fast a page loads on its own. It says little about what happens between two pages. So I measured that part separately, and found that every menu click was taking a detour.

---

## What I Already Had

The site is built with Astro and hosted on GitHub Pages behind Cloudflare. It had two things in place to make navigation smooth:

- **View transitions**, a small CSS feature that fades one page into the next.
- **Prefetching**, which downloads the HTML of a page when the mouse rests on its link.

Both worked, so I assumed navigation was already as good as it could be. I was wrong.

---

## Measuring the Click

I worked on this with Claude Code, which wrote and ran the test scripts. The first test opened the homepage of the live site, clicked a menu link without hovering first, and recorded the time until the next page appeared. Each sample started with an empty browser cache.

The browser already keeps the numbers I needed. You can paste this into the console after opening a page from a link:

```javascript
const [nav] = performance.getEntriesByType("navigation");

console.log(nav.redirectCount); // how many redirects happened
console.log(nav.redirectEnd - nav.redirectStart); // time spent on them, in ms
```

The result was `1` for every click. The redirect alone took about **90 ms** (median).

---

## Finding 1: Every Link Went Through a Redirect

My menu linked to `/blog`. Astro builds that page as `blog/index.html`, so its real address on GitHub Pages is `/blog/`, with a slash at the end. The server answered each click with a redirect to the correct address, and the browser had to ask again.

It is like going to an office and being told at the front desk that the entrance is next door. You still get in, but you walk twice.

The fix was to link to the final address everywhere:

```diff
- <a href="/blog">~/blog</a>
+ <a href="/blog/">~/blog</a>
```

The same problem was in the article cards, tags, categories, and showcase links. To be sure I caught them all, I searched the built HTML for internal links without a trailing slash:

```bash
grep -rhoE 'href="/(blog|showcase|tag|category)[^".]*[^/"]"' dist --include=index.html
```

This is easy to miss because nothing looks broken. The page opens, the address bar shows the right URL, and the dev server doesn't redirect at all.

---

## Finding 2: The Browser Could Prepare More

Prefetching only downloads the HTML. The browser still has to build the page and load its fonts and images after the click.

The [Speculation Rules API](https://developer.mozilla.org/en-US/docs/Web/API/Speculation_Rules_API) can go further and **prerender** the page: the browser builds it in the background, then shows it when you click. The rules are a small block of JSON in the page:

```html
<script type="speculationrules">
{
  "prerender": [{
    "where": {
      "and": [
        { "href_matches": "/*" },
        { "not": { "href_matches": "/*.*" } },
        { "not": { "href_matches": "/showcase/*/" } }
      ]
    },
    "eagerness": "moderate"
  }],
  "prefetch": [{
    "where": { "href_matches": "/showcase/*/" },
    "eagerness": "moderate"
  }]
}
</script>
```

- **`moderate`** waits until the mouse rests on a link for a moment, so the browser doesn't prepare every page on the screen.
- **Files such as my CV** are skipped by the `/*.*` pattern.
- **Showcase projects** are only prefetched. They contain large images and videos, and preparing them in full would waste a visitor's data.

I also shortened the fade between pages from about 0.3 to 0.16 seconds.

### Two Things to Watch Out For

A prerendered page runs its JavaScript before anyone sees it. That caused two problems I had to handle.

**Analytics:** a page that is prepared but never opened could be counted as a visit. I now load the tracker only when the page is really shown:

```javascript
if (document.prerendering) {
  document.addEventListener("prerenderingchange", loadTracker, { once: true });
} else {
  loadTracker();
}
```

**Theme:** if a visitor switches to light mode after a page was prepared, that page would still open in dark mode. The script that sets the theme now runs again on `prerenderingchange`.

---

## Results: Before and After

I ran the same script on the live site before and after the deploy, with 16 clicks each. These are the median times for a direct click, without any hover:

![Direct click before and after: HTML received went from 232 ms to 113 ms, and first paint went from 454 ms to 279 ms](/images/faster-navigation/direct-click-before-after.webp)

First paint came about **39% sooner**. Most of that is the missing redirect, since the HTML itself arrived in half the time.

The second test gave the browser half a second to prepare the page before the click, which is similar to hovering over a link. I compared three setups, again with 16 clicks each:

![Prepared click in three setups: first paint was 299 ms with redirect and prefetch, 155 ms with prefetch only, and 211 ms with prerender. Fonts and images were ready after 241 ms, 149 ms, and 66 ms](/images/faster-navigation/prepared-click-setups.webp)

This one surprised me. Prerendering did **not** make the first paint faster than prefetching. In my test it was even a little slower. What it did improve was the rest of the page: fonts and visible images were ready after 66 ms instead of 149 ms.

I kept prerendering for that reason. The page appears more complete, with less popping in after it opens.

These numbers have limits. They come from one laptop, one connection, and a desktop version of Chromium, and single clicks varied a lot. Phones have no hover, so they mostly benefit from the first fix. Browsers without Speculation Rules support ignore the block and navigate as usual.

---

## Final Thoughts

I started out looking for a clever technique, and the biggest improvement came from adding a slash to my links.

If your static site feels slower than its PageSpeed score suggests, check `redirectCount` before adding anything new. It takes a minute, and removing a redirect helps every visitor in every browser. Prerendering is a good next step, as long as you check what your scripts do before the page is visible.

If you find the same thing on your own site, I'd be happy to [hear about it](mailto:work@hadiset.com).
