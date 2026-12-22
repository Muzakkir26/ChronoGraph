# ChronoGraph Frontend

Next.js (App Router) + React + TypeScript + Tailwind CSS v4 + React Flow interface for ChronoGraph, a Temporal GraphRAG assistant for engineering history.

## Folder Structure

```text
frontend/
├── public/                        # Static assets
├── src/
│   ├── __tests__/                 # Vitest + Testing Library component & workspace tests
│   ├── app/
│   │   ├── favicon.ico
│   │   ├── layout.tsx             # Root entry layout (Geist fonts, metadata, viewport, styles)
│   │   └── page.tsx               # Main chat page (`/`)
│   ├── components/
│   │   ├── chat/                  # ChatInterface, ChatMessageList, UserMessage, AssistantMessage, ChatInput, useCopyFeedback
│   │   ├── graph/                 # KnowledgeGraphCanvas, PersonNode, TechnologyNode, RelationEdge, GraphContextPanel
│   │   ├── layout/                # Sidebar, AppHeader, BrandLogo, SourcesView, ChronoWorkspace
│   │   ├── timeline/              # DecisionTimeline (chronological engineering decision timeline)
│   │   └── index.ts               # Component barrel exports
│   ├── data/
│   │   ├── graphData.ts           # Person/Technology graph datasets and directional edge builders
│   │   ├── mockResponder.ts       # Topic-aware timeline & citation response builder
│   │   ├── sampleConversation.ts  # Conversation history threads and source citation fixtures
│   │   ├── samplePrompts.ts       # Starter queries, graph schema metadata, and source channels
│   │   ├── timelineData.ts        # Chronological timeline datasets and date sorting helpers
│   │   └── types.ts               # TypeScript contracts aligned with graph/models.py
│   └── styles/
│       └── globals.css            # Tailwind CSS v4 + React Flow styles & semantic theme tokens
├── next.config.ts                 # Next.js + @tailwindcss/turbopack configuration
├── vitest.config.mts              # Vitest configuration
├── vitest.setup.ts                # Testing Library & DOM test setup
└── package.json
```

## Development Scripts

Run from `ChronoGraph/frontend/`:

```bash
npm run dev     # Start Next.js dev server on http://localhost:3000
npm test        # Run frontend component tests with Vitest
npm run build   # Production build & TypeScript/Tailwind verification
npm run lint    # Run ESLint
```
