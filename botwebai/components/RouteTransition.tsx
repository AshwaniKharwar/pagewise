"use client";

import { createContext, useContext, useEffect, useOptimistic, type ReactNode } from "react";
import { usePathname } from "next/navigation";
import { RouteSkeleton } from "@/components/RouteSkeleton";
import { routeNavigationStartEvent } from "@/lib/route-navigation";

const RoutePendingContext = createContext(false);

export function RouteTransition({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [pending, setPending] = useOptimistic(false);
  const workspace = /^\/(dashboard|admin)(\/|$)/.test(pathname);

  useEffect(() => {
    function handleNavigation(event: Event) {
      const href = (event as CustomEvent<string>).detail;
      const destination = new URL(href, window.location.href);
      if (destination.pathname !== pathname) {
        // Next calls the instrumentation hook inside its navigation transition.
        // React clears this optimistic state when that transition ends.
        setPending(true);
      }
    }

    window.addEventListener(routeNavigationStartEvent, handleNavigation);
    return () => window.removeEventListener(routeNavigationStartEvent, handleNavigation);
  }, [pathname, setPending]);

  return (
    <RoutePendingContext.Provider value={pending}>
      {children}
      {pending && !workspace && (
        <div className="fixed inset-0 z-40 overflow-hidden bg-background">
          <RouteSkeleton fullPage />
        </div>
      )}
    </RoutePendingContext.Provider>
  );
}

export function WorkspaceRouteContent({ children }: { children: ReactNode }) {
  const pending = useContext(RoutePendingContext);

  return (
    <div className="relative min-h-0 flex-1 [--workspace-gutter:--spacing(4)] sm:[--workspace-gutter:--spacing(6)]">
      <main inert={pending} className="relative z-0 h-full overflow-x-hidden overflow-y-auto px-(--workspace-gutter)">
        {children}
      </main>
      {pending && (
        <div className="absolute inset-0 overflow-hidden bg-background px-(--workspace-gutter)">
          <RouteSkeleton />
        </div>
      )}
    </div>
  );
}
