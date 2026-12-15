import {
  AppHeader,
  ChatWorkspacePlaceholder,
  GraphPanelPlaceholder,
} from "@/components";

/**
 * Main ChronoGraph entry page (`/`).
 */
export default function Home() {
  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      <AppHeader />

      <main className="mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 gap-6 px-4 py-6 sm:px-6 lg:grid-cols-12">
        <div className="flex flex-col lg:col-span-7">
          <ChatWorkspacePlaceholder />
        </div>
        <div className="flex flex-col lg:col-span-5">
          <GraphPanelPlaceholder />
        </div>
      </main>
    </div>
  );
}
