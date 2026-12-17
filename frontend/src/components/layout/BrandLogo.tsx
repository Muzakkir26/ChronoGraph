/**
 * Shared ChronoGraph graph-node brand mark used in the sidebar and header.
 */
export function BrandLogo({ className = "h-5 w-5" }: { className?: string }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
    >
      <circle cx="6" cy="18" r="2.5" />
      <circle cx="12" cy="7" r="2.5" />
      <circle cx="18" cy="15" r="2.5" />
      <path d="M7.6 16.1 10.6 9.1" />
      <path d="M13.7 8.9 16.5 13" />
    </svg>
  );
}
