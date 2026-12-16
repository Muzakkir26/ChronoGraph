import { AppHeader, ChronoWorkspace } from "@/components";

/**
 * Main ChronoGraph chat page (`/`).
 */
export default function Home() {
  return (
    <div className="flex min-h-dvh flex-col bg-background text-foreground lg:h-dvh lg:overflow-hidden">
      <AppHeader />
      <ChronoWorkspace />
    </div>
  );
}
