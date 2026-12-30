// A post is listed only when it is not a draft and its publish date has arrived.
// The site is statically built, so "now" is the build time: a future-dated post
// appears on the first build on or after its date (a push or a manual rebuild).
export function isPublished(
  data: { draft?: boolean; publish_date: Date },
  now: Date = new Date(),
): boolean {
  return !data.draft && data.publish_date.getTime() <= now.getTime();
}

export function formatDate(date: Date): string {
  return new Intl.DateTimeFormat('en-GB', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  }).format(date);
}

export function calculateReadTimes(content: string): number  {
  const wordsPerMinute = 250;
  const words = content.trim().split(/\s+/).length;
  return Math.ceil(words / wordsPerMinute);
}

export function slugify(text: string): string {
  return text
    .toLocaleLowerCase()
    .replace(/[^\w\s-]/g, '')
    .replace(/\s+/g, '-')
    .trim();
}