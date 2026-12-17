# hadiset.com

Source of [hadiset.com](https://hadiset.com), the portfolio and blog of Hadi Setiawan, Full Stack Web Developer and Server Administrator.

Built with [Astro](https://astro.build), [Tailwind CSS v4](https://tailwindcss.com) and MDX. Pages are static, and interactivity is plain JavaScript with no UI framework.

## Development

```sh
npm install
npm run dev
```

| Command | Action |
| :-- | :-- |
| `npm run dev` | Dev server at `localhost:4321` |
| `npm run build` | Static build to `./dist/` |
| `npm run preview` | Serve the built site |
| `npm run check` | Type check `.astro` and TypeScript files |

## Structure

| Path | Contents |
| :-- | :-- |
| `src/data/` | Profile facts, homepage copy and the showcase list |
| `src/content/blog/` | Blog posts (Markdown/MDX) |
| `src/pages/showcase/` | Landing pages recreated from Figma designs |
| `public/showcase/visit-brosem/` | Build output of the Visit Bromo Semeru site, whose source is a separate project |
| `docs/design-guide.md` | Design system and copy rules (in Indonesian) |

## Deployment

Every push to `main` builds and deploys the site to GitHub Pages through `.github/workflows/deploy.yml`.
