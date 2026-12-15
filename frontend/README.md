# ChronoGraph Frontend (Member-02)

Next.js (App Router) + React + TypeScript + Tailwind CSS v4 workspace for the ChronoGraph chat interface, timeline/graph view, and citation highlighting.

## Folder Structure

```text
frontend/
├── public/                     # Static assets
├── src/
│   ├── app/
│   │   ├── favicon.ico
│   │   ├── layout.tsx          # Root entry layout (Geist fonts, metadata, global styles)
│   │   └── page.tsx            # Main route (`/`) rendering the workspace shell
│   ├── components/
│   │   ├── chat/               # Chat interface components (Week 1)
│   │   ├── graph/              # Graph/timeline & citation panel components (Week 2-3)
│   │   ├── layout/             # App header and structural shell components
│   │   └── index.ts            # Component barrel exports
│   ├── data/
│   │   ├── samplePrompts.ts    # Starter queries & Neo4j node label metadata
│   │   └── types.ts            # TypeScript contracts aligned with graph/models.py
│   └── styles/
│       └── globals.css         # Tailwind CSS v4 (`@import "tailwindcss"`) + theme tokens
├── next.config.ts              # Next.js + @tailwindcss/turbopack configuration
└── package.json
```

## Development Scripts

Run from `ChronoGraph/frontend/`:

```bash
npm run dev     # Start Next.js dev server on http://localhost:3000
npm run build   # Production build & TypeScript/Tailwind verification
npm run lint    # Run ESLint
```
