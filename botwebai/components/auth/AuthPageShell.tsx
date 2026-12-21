import type { ReactNode } from "react";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { BrandLogo } from "@/components/BrandLogo";
import { Button } from "@/components/ui/button";
import { ProductPhonePreview } from "@/components/hero-chat-demo/ProductPhonePreview";
import styles from "./auth-page.module.css";

type AuthPageShellProps = {
  title: string;
  description: ReactNode;
  alternate: { href: string; label: string };
  showMobilePreview?: boolean;
  children: ReactNode;
};

export function AuthPageShell({ title, description, alternate, showMobilePreview = true, children }: AuthPageShellProps) {
  return (
    <div className="flex min-h-svh flex-col bg-background text-foreground">
      <header className="mx-auto flex w-full max-w-[1320px] items-center justify-between gap-3 px-5 py-4 sm:px-8 lg:px-10 lg:py-6">
        <Link href="/" className="flex items-center gap-2.5 rounded-lg text-lg font-bold tracking-tight focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring">
          <BrandLogo className="size-8" />
          BotWebAI
        </Link>
        <Button asChild variant="outline" className="h-10 rounded-full bg-card px-4 font-semibold shadow-none">
          <Link href={alternate.href}>{alternate.label}</Link>
        </Button>
      </header>

      <main className="mx-auto grid w-full max-w-[1320px] flex-1 content-center items-center gap-y-3 px-5 py-4 sm:px-8 lg:grid-cols-[1.12fr_1fr] lg:gap-x-12 lg:px-10 lg:py-3 xl:gap-x-20">
        <section aria-labelledby="auth-title" className="mx-auto w-full max-w-[408px] py-1 lg:py-8">
          <h1 id="auth-title" className="text-balance text-[clamp(1.9rem,8vw,2.75rem)] leading-[1.04] font-bold tracking-[-0.045em]">
            {title}
          </h1>
          <p className="mt-2.5 mb-6 text-[15px] leading-relaxed text-muted-foreground">{description}</p>
          {children}
          <p className="mt-5 text-xs leading-relaxed text-muted-foreground">
            By continuing, you agree to the{" "}
            <Link href="/terms" className="font-medium whitespace-nowrap text-foreground underline underline-offset-3 hover:text-brand">
              Terms of Service
            </Link>{" "}
            and{" "}
            <Link href="/privacy" className="font-medium whitespace-nowrap text-foreground underline underline-offset-3 hover:text-brand">
              Privacy Policy
            </Link>.
          </p>
        </section>

        <aside className={`${styles.preview} -order-1 ${showMobilePreview ? "block" : "hidden"} text-center lg:block`}>
          <div className="mx-auto w-full max-w-[350px] lg:max-w-[520px]">
            <ProductPhonePreview id="auth-product-scene" />
          </div>
          <div className="hidden px-4 pb-2 lg:block">
            <h2 className="text-[clamp(2rem,4vw,3.45rem)] leading-[0.98] font-bold tracking-[-0.045em]">
              Make your website<br /> <span className="text-brand">more helpful.</span>
            </h2>
            <p className="mx-auto mt-3.5 max-w-[300px] text-[15px] leading-relaxed text-muted-foreground">
              Give visitors answers from your website, help center, and PDFs.
            </p>
            <Link href="/how-it-works" className="mt-5 inline-flex items-center gap-1.5 rounded-sm text-sm font-semibold text-brand underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring">
              See how it works <ArrowUpRight aria-hidden="true" className="size-4" />
            </Link>
          </div>
        </aside>
      </main>

      <footer className="mx-auto w-full max-w-[1320px] px-5 py-5 text-xs text-muted-foreground sm:px-8 lg:px-10">
        © {new Date().getFullYear()} BotWebAI
      </footer>
    </div>
  );
}
