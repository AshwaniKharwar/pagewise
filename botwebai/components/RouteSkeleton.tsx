import { cn } from "@/lib/utils";

export function RouteSkeleton({ fullPage = false }: { fullPage?: boolean }) {
  return (
    <div
      role="status"
      className={cn(
        "mx-auto w-full max-w-[1320px] pb-8",
        fullPage ? "min-h-svh px-5 pt-25 sm:px-8 lg:px-10 lg:pt-29" : "pt-5",
      )}
    >
      <span className="sr-only">Loading page</span>
      <div aria-hidden="true" className="space-y-5 motion-safe:animate-pulse">
        <div className="space-y-3 rounded-3xl border border-border bg-secondary p-5 sm:p-7">
          <div className="h-3 w-20 rounded-full bg-brand/20" />
          <div className="h-8 w-3/4 max-w-md rounded-lg bg-brand/15 sm:h-10" />
          <div className="h-4 w-full max-w-lg rounded-full bg-brand/10" />
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((card) => (
            <div key={card} className="space-y-4 rounded-2xl border border-border bg-card p-5">
              <div className="size-9 rounded-xl bg-muted" />
              <div className="h-4 w-2/3 rounded-full bg-muted" />
              <div className="h-3 w-full rounded-full bg-muted" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
