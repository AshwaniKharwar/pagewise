import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, Check, CircleCheck } from "lucide-react";
import { MarketingIntro } from "@/components/MarketingIntro";
import { MarketingNav } from "@/components/MarketingNav";
import { MarketingFooter } from "@/components/MarketingFooter";
import { Button } from "@/components/ui/button";
import { formatPlanPrice, PLANS } from "@/lib/plans";
import { cn } from "@/lib/utils";

export const metadata: Metadata = {
  title: "Plans",
  description:
    "Pagewise pricing plans: Free, Starter, and Pro. Start on the free plan — no credit card required.",
};

export default function PlansPage() {
  return (
    <div className="relative min-h-screen overflow-x-hidden bg-background text-foreground">
      <MarketingNav />

      <MarketingIntro
        label="Pricing"
        title={<>Simple, transparent <span className="text-brand">pricing</span></>}
        description="Start on the free plan. Upgrade when you need more conversations, branding control, or assistants."
        centered
      />

      <section className="py-16 lg:py-24">
        <div className="mx-auto grid max-w-[1320px] items-stretch gap-5 px-6 lg:grid-cols-3 lg:gap-6 lg:px-12">
          {PLANS.map((plan) => (
            <article
              key={plan.id}
              className={cn(
                "relative flex h-full flex-col rounded-[24px] border border-border bg-card p-7",
                plan.popular &&
                  "border-brand/45 bg-brand-surface ring-1 ring-brand/15"
              )}
            >
              {plan.popular && (
                <span className="absolute -top-3 right-6 rounded-full bg-brand px-3 py-1 text-xs font-semibold text-background">
                  Most Popular
                </span>
              )}

              <h2 className="font-display text-3xl tracking-tight">{plan.name}</h2>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{plan.description}</p>

              <div className="mt-8">
                <p className="font-display text-4xl tracking-tight">{formatPlanPrice(plan)}</p>
                <p className="mt-1 text-sm text-muted-foreground">
                  {plan.isPaid ? "per month" : "forever"}
                </p>
              </div>

              <ul className="mt-8 flex-1 space-y-3">
                {plan.features.map((feature) => (
                  <li key={feature} className="flex items-start gap-2 text-sm">
                    <Check className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{feature}</span>
                  </li>
                ))}
              </ul>

              <Button
                asChild
                className={cn(
                  "mt-8 h-11 w-full rounded-full",
                  plan.popular
                    ? "bg-primary text-primary-foreground hover:bg-primary/90"
                    : "border border-foreground/20 bg-transparent text-foreground hover:bg-secondary"
                )}
              >
                <Link href="/signup">
                  {!plan.isPaid ? "Start free" : `Get ${plan.name}`}
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Link>
              </Button>
            </article>
          ))}
        </div>

        <div className="mx-auto mt-10 flex max-w-[1320px] flex-wrap items-center justify-center gap-4 px-6 text-xs text-muted-foreground lg:px-12">
          <span className="inline-flex items-center gap-1.5">
            <CircleCheck className="h-3.5 w-3.5" />
            No credit card required
          </span>
          <span className="inline-flex items-center gap-1.5">
            <CircleCheck className="h-3.5 w-3.5" />
            Cancel anytime
          </span>
          <span className="inline-flex items-center gap-1.5">
            <CircleCheck className="h-3.5 w-3.5" />
            Manage billing in the dashboard
          </span>
        </div>
      </section>

      <MarketingFooter />
    </div>
  );
}
