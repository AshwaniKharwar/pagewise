import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

type MarketingIntroProps = {
  label: string;
  title: ReactNode;
  description: ReactNode;
  centered?: boolean;
  readingWidth?: boolean;
  children?: ReactNode;
};

export function MarketingIntro({ label, title, description, centered, readingWidth, children }: MarketingIntroProps) {
  return (
    <section
      aria-labelledby="page-title"
      className={cn(
        "mx-auto px-5 pt-25 sm:px-8 lg:px-10 lg:pt-29",
        readingWidth ? "max-w-[980px]" : "max-w-[1320px]",
      )}
    >
      <div className={cn(
        "relative isolate overflow-hidden rounded-[28px] border border-border bg-secondary px-5 py-9 sm:px-9 lg:rounded-[34px] lg:px-12 lg:py-14",
        centered && "text-center",
      )}>
        <div className="marketing-wash pointer-events-none absolute inset-0 -z-10" aria-hidden="true" />
        <p className="text-sm font-semibold text-brand">{label}</p>
        <h1 id="page-title" className="mt-3 text-balance font-display text-[clamp(2.35rem,6vw,4.6rem)] leading-[0.99]">
          {title}
        </h1>
        <p className={cn("mt-4 max-w-2xl text-base leading-relaxed text-muted-foreground sm:text-lg", centered && "mx-auto")}>
          {description}
        </p>
        {children}
      </div>
    </section>
  );
}
