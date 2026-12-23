import Link from "next/link";
import { BrandLogo } from "@/components/BrandLogo";

export function MarketingFooter() {
  return (
    <footer className="relative z-10 border-t border-border bg-secondary py-16">
      <div className="mx-auto grid max-w-[1320px] gap-12 px-5 sm:px-8 lg:grid-cols-[1.2fr_2fr] lg:px-10">
        <div>
          <Link href="/" className="flex items-center gap-2.5">
            <BrandLogo className="size-9" />
            <span className="font-display text-2xl tracking-tight">Pagewise</span>
          </Link>
          <p className="mt-4 max-w-sm text-sm leading-relaxed text-muted-foreground">
            The platform for teams who ship support. Build, deploy, and scale AI grounded in your
            own knowledge.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-8 sm:grid-cols-4">
          <div className="space-y-3 text-sm">
            <p className="font-medium">Product</p>
            <Link href="/#features" className="block text-muted-foreground hover:text-brand">
              Features
            </Link>
            <Link href="/how-it-works" className="block text-muted-foreground hover:text-brand">
              How it works
            </Link>
            <Link href="/plans" className="block text-muted-foreground hover:text-brand">
              Pricing
            </Link>
          </div>
          <div className="space-y-3 text-sm">
            <p className="font-medium">Resources</p>
            <Link href="/docs" className="block text-muted-foreground hover:text-brand">
              Documentation
            </Link>
            <Link href="/how-it-works" className="block text-muted-foreground hover:text-brand">
              How it works
            </Link>
            <Link href="/#how-it-works" className="block text-muted-foreground hover:text-brand">
              Embed widget
            </Link>
          </div>
          <div className="space-y-3 text-sm">
            <p className="font-medium">Company</p>
            <Link href="/about" className="block text-muted-foreground hover:text-brand">
              About
            </Link>
            <Link href="/contact" className="block text-muted-foreground hover:text-brand">
              Contact
            </Link>
          </div>
          <div className="space-y-3 text-sm">
            <p className="font-medium">Legal</p>
            <Link href="/privacy" className="block text-muted-foreground hover:text-brand">
              Privacy
            </Link>
            <Link href="/terms" className="block text-muted-foreground hover:text-brand">
              Terms
            </Link>
            <Link href="/#security" className="block text-muted-foreground hover:text-brand">
              Security
            </Link>
          </div>
        </div>
      </div>

      <div className="mx-auto mt-12 flex max-w-[1320px] flex-wrap items-center justify-between gap-3 border-t border-foreground/10 px-5 sm:px-8 pt-8 text-sm text-muted-foreground lg:px-10">
        <p>© {new Date().getFullYear()} Pagewise. All rights reserved.</p>
        <p className="inline-flex items-center gap-2 font-mono text-xs">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
          All systems operational
        </p>
      </div>
    </footer>
  );
}
