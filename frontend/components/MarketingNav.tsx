"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";
import { useSession } from "@/lib/auth-client";
import { BrandLogo } from "@/components/BrandLogo";
import { ThemeToggle } from "@/components/theme-toggle";
import { UserMenu } from "@/components/user-menu";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const defaultLinks = [
  { name: "Features", href: "/#features" },
  { name: "How it works", href: "/#how-it-works" },
  { name: "Pricing", href: "/plans" },
];

type MarketingNavProps = {
  links?: { name: string; href: string }[];
  ctaLabel?: string;
  ctaHref?: string;
};

export function MarketingNav({
  links = defaultLinks,
  ctaLabel = "Start creating",
  ctaHref = "/signup",
}: MarketingNavProps) {
  const [scrolled, setScrolled] = useState(false);
  const [openPath, setOpenPath] = useState<string | null>(null);
  const menuToggle = useRef<HTMLButtonElement>(null);
  const { data: session, isPending } = useSession();
  const pathname = usePathname();
  const mobileOpen = openPath === pathname;
  const closeMenu = () => setOpenPath(null);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!mobileOpen) return;
    const previousOverflow = document.body.style.overflow;
    const widgetHost = document.getElementById("ttw-widget-host");
    const previousDisplay = widgetHost?.style.display ?? "";
    const desktop = window.matchMedia("(min-width: 768px)");
    const onResize = () => {
      if (desktop.matches) setOpenPath(null);
    };
    const onEscape = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      setOpenPath(null);
      menuToggle.current?.focus();
    };
    document.body.style.overflow = "hidden";
    if (widgetHost) widgetHost.style.display = "none";
    window.addEventListener("keydown", onEscape);
    desktop.addEventListener("change", onResize);
    return () => {
      document.body.style.overflow = previousOverflow;
      if (widgetHost) widgetHost.style.display = previousDisplay;
      window.removeEventListener("keydown", onEscape);
      desktop.removeEventListener("change", onResize);
    };
  }, [mobileOpen]);

  const elevated = scrolled || mobileOpen;

  return (
    <header
      className={cn(
        "fixed z-50 transition-all duration-500",
        scrolled ? "top-4 left-4 right-4" : "top-0 left-0 right-0"
      )}
    >
      <nav
        className={cn(
          "relative z-50 mx-auto transition-all duration-500",
          elevated
            ? "max-w-[1200px] rounded-[22px] border border-border bg-card/90 shadow-sm backdrop-blur-xl"
            : "max-w-[1320px] bg-transparent"
        )}
      >
        <div
          className={cn(
            "flex items-center justify-between px-5 transition-all duration-300 sm:px-8 lg:px-10",
            scrolled ? "h-14" : "h-20"
          )}
        >
          <Link href="/" className="group flex items-center gap-2.5" id="nav-logo">
            <BrandLogo
              className={cn(
                "transition-all duration-500",
                scrolled ? "size-7" : "size-9"
              )}
            />
            <span
              className={cn(
                "font-bold tracking-tight text-foreground transition-all duration-300",
                scrolled ? "text-lg" : "text-xl"
              )}
            >
              Pagewise
            </span>
          </Link>

          <div className="hidden items-center gap-8 md:flex">
            {links.map((link) => (
              <Link
                key={link.name}
                href={link.href}
                className="group relative text-sm font-medium text-muted-foreground transition-colors hover:text-brand"
              >
                {link.name}
                <span className="absolute -bottom-1 left-0 h-px w-0 bg-brand transition-all duration-300 group-hover:w-full" />
              </Link>
            ))}
          </div>

          <div className="flex shrink-0 items-center gap-2 md:gap-3">
            <ThemeToggle />
            <div className="hidden items-center gap-4 md:flex">
              {isPending ? (
                <div className="h-8 w-20 animate-pulse rounded-full bg-muted" />
              ) : session?.user ? (
                <UserMenu />
              ) : (
                <>
                  <Link
                    href="/login"
                    id="nav-login"
                    className={cn(
                      "text-foreground/70 transition-all duration-500 hover:text-foreground",
                      scrolled ? "text-xs" : "text-sm"
                    )}
                  >
                    Sign in
                  </Link>
                  <Button
                    asChild
                    size="sm"
                    className={cn(
                      "rounded-full bg-primary text-primary-foreground transition-all duration-500 hover:bg-primary/90",
                      scrolled ? "h-8 px-4 text-xs" : "px-6"
                    )}
                  >
                    <Link href={ctaHref} id="nav-signup">
                      {ctaLabel}
                    </Link>
                  </Button>
                </>
              )}
            </div>

            <button
              ref={menuToggle}
              type="button"
              onClick={() => setOpenPath(mobileOpen ? null : pathname)}
              className="rounded-full border border-border bg-card p-2 md:hidden"
              aria-label="Toggle menu"
              aria-expanded={mobileOpen}
              aria-controls="mobile-marketing-menu"
            >
              {mobileOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
            </button>
          </div>
        </div>
      </nav>

      <div
        id="mobile-marketing-menu"
        inert={!mobileOpen}
        aria-hidden={!mobileOpen}
        className={cn(
          "fixed inset-0 z-40 bg-secondary transition-opacity duration-300 md:hidden",
          mobileOpen ? "pointer-events-auto opacity-100" : "pointer-events-none opacity-0"
        )}
      >
        <div className="flex h-full flex-col px-8 pt-28 pb-8">
          <div className="flex flex-1 flex-col justify-center gap-8">
            {links.map((link) => (
              <Link
                key={link.name}
                href={link.href}
                onClick={closeMenu}
                className={cn(
                  "font-display text-4xl text-foreground transition-all duration-300 hover:text-brand sm:text-5xl",
                  mobileOpen ? "translate-y-0 opacity-100" : "translate-y-4 opacity-0"
                )}
              >
                {link.name}
              </Link>
            ))}
          </div>

          <div
            className={cn(
              "flex gap-4 border-t border-foreground/10 pt-8 transition-all duration-500",
              mobileOpen ? "translate-y-0 opacity-100" : "translate-y-4 opacity-0"
            )}
            style={{ transitionDelay: mobileOpen ? "300ms" : "0ms" }}
          >
            {session?.user ? (
              <div className="flex w-full items-center justify-between">
                <UserMenu />
                <Button
                  asChild
                  className="h-14 rounded-full bg-primary px-8 text-base text-primary-foreground"
                >
                  <Link href="/dashboard" onClick={closeMenu}>
                    Dashboard
                  </Link>
                </Button>
              </div>
            ) : (
              <>
                <Button
                  asChild
                  variant="outline"
                  className="h-14 flex-1 rounded-full text-base"
                >
                  <Link href="/login" onClick={closeMenu}>
                    Sign in
                  </Link>
                </Button>
                <Button
                  asChild
                  className="h-14 flex-1 rounded-full bg-primary text-base text-primary-foreground"
                >
                  <Link href={ctaHref} onClick={closeMenu}>
                    {ctaLabel}
                  </Link>
                </Button>
              </>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
