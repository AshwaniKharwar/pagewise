"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Brain,
  Check,
  ChevronLeft,
  ChevronRight,
  Code2,
  Database,
  FileText,
  Layers,
  Lock,
  MessageSquare,
  RefreshCw,
  Search,
  Shield,
  Zap,
} from "lucide-react";
import { ProductPhonePreview } from "@/components/hero-chat-demo/ProductPhonePreview";
import { HeroChatDemo } from "@/components/hero-chat-demo/HeroChatDemo";
import { MarketingFooter } from "@/components/MarketingFooter";
import { MarketingNav } from "@/components/MarketingNav";
import { Button } from "@/components/ui/button";
import { formatPlanPrice, PLANS } from "@/lib/plans";
import { cn } from "@/lib/utils";

const stats = [
  { value: "10 min", label: "average setup" },
  { value: "62%", label: "instant answers" },
  { value: "1 script", label: "to go live" },
  { value: "24/7", label: "grounded support" },
];

const capabilities = [
  {
    title: "RAG-grounded answers",
    copy: "Every response is retrieved from your knowledge base — not hallucinated from general training data.",
    icon: BookOpen,
  },
  {
    title: "Three-tier intelligence",
    copy: "Instant lookup, pattern matching, then deep reasoning. Use the cheapest option first, escalate only when needed.",
    icon: Brain,
  },
  {
    title: "One-script embed",
    copy: "Drop a single tag on your site. Your AI assistant goes live in minutes — no engineering sprint.",
    icon: Code2,
  },
  {
    title: "Smart escalation",
    copy: "When confidence is low, hand off to your team with full context instead of guessing and embarrassing your brand.",
    icon: MessageSquare,
  },
];

const steps = [
  {
    roman: "I",
    title: "Connect your content",
    copy: "Paste your URL or upload docs. We crawl, chunk, and embed your knowledge automatically.",
  },
  {
    roman: "II",
    title: "Set your guardrails",
    copy: "Define tone, escalation rules, and what your AI can and cannot say.",
  },
  {
    roman: "III",
    title: "Ship to your site",
    copy: "Add one script tag. Visitors get accurate, sourced answers in under 30 seconds of setup.",
  },
];

const widgetEmbedSnippet = `<script
  src="https://botwebai.com/api/widget/widget.js"
  data-bot="bot-name"
  data-api-key="ttw_0b5e3a4619d048b7495af65573"
></script>`;

const ragPipeline = [
  { icon: FileText, label: "Knowledge Sources", sub: "PDF, TXT, URLs" },
  { icon: Layers, label: "Smart Chunking", sub: "1,000 tokens + overlap" },
  { icon: Database, label: "Vector Embeddings", sub: "Gemini / OpenAI" },
  { icon: Search, label: "Similarity Search", sub: "Top-K retrieval" },
  { icon: RefreshCw, label: "Incremental Sync", sub: "Hash-based updates" },
  { icon: Zap, label: "Grounded Response", sub: "Source attribution" },
];

const securityItems = [
  {
    title: "Your data stays yours",
    copy: "Knowledge and conversations are only used for your assistants — never to train foundation models.",
  },
  {
    title: "Encryption everywhere",
    copy: "AES-256 at rest and TLS in transit. Industry-standard protection across the stack.",
  },
  {
    title: "Tenant isolation",
    copy: "Per-assistant API keys and isolated data so users only access what they own.",
  },
  {
    title: "Authenticated routes",
    copy: "Management APIs require auth. Widget traffic uses scoped keys — no open backdoors.",
  },
];

const testimonials = [
  {
    quote:
      "We considered building RAG in-house. The estimate was 4 months and two senior engineers. BotWebAI gave us grounded AI support in a single afternoon.",
    name: "James Miller",
    role: "CTO, SaaS startup",
    result: "Months of eng → one afternoon",
  },
  {
    quote:
      "Setup took under ten minutes. Paste the URL, drop the script, and our docs started answering real customer questions with sources attached.",
    name: "Sarah Chen",
    role: "Head of Support, Meridian",
    result: "10× faster first response",
  },
  {
    quote:
      "The escalation handoff is the killer feature. When AI isn't sure, our team gets full context instead of a confused customer.",
    name: "Alex Rivera",
    role: "Founder, Flux Systems",
    result: "Higher CSAT, fewer tickets",
  },
];

const faqs = [
  {
    q: "Will the AI give wrong answers?",
    a: "BotWebAI uses RAG-grounded resolution from your verified knowledge base. When confidence is low, it escalates to your team with full context.",
  },
  {
    q: "How long does setup take?",
    a: "Average team goes live in under 10 minutes. Paste your URL, let AI index your docs, and add one script tag.",
  },
  {
    q: "Why not build RAG in-house?",
    a: "A production RAG pipeline typically takes 3–6 months of senior engineering. We built it so you don't have to.",
  },
  {
    q: "Is the chat data secure?",
    a: "Encrypted at rest and in transit. Per-assistant API keys, authenticated management routes, and tenant-isolated data.",
  },
];

const integrations = [
  "Websites",
  "Docs",
  "PDFs",
  "FAQs",
  "Help Centers",
  "React",
  "Next.js",
  "WordPress",
  "Webhooks",
  "API",
  "Notion",
  "Markdown",
];

export default function LandingPage() {
  const [testimonialIndex, setTestimonialIndex] = useState(0);
  const activeTestimonial = testimonials[testimonialIndex];

  useEffect(() => {
    const id = window.setInterval(() => {
      setTestimonialIndex((i) => (i + 1) % testimonials.length);
    }, 6000);
    return () => window.clearInterval(id);
  }, []);

  return (
    <div className="relative min-h-screen overflow-x-hidden bg-background text-foreground">
      <MarketingNav />

      <section aria-labelledby="hero-headline" className="mx-auto max-w-[1320px] px-5 pt-26 pb-9 sm:px-8 sm:pt-30 lg:px-10 lg:pt-32 lg:pb-14">
        <div className="grid items-center gap-7 lg:grid-cols-[1fr_1.04fr] lg:gap-12">
          <div className="min-w-0">
            <h1 id="hero-headline" className="font-display text-[clamp(2.75rem,7.2vw,5rem)] leading-[0.98]">
              Turn your docs <span className="block text-brand">into answers.</span>
            </h1>
            <p className="mt-5 max-w-[28rem] text-base leading-relaxed text-muted-foreground sm:text-lg">
              Give visitors answers from your website, help center, and PDFs. Add the BotWebAI chat widget with a single script.
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-3">
              <Button asChild size="lg" className="group h-12 px-5 sm:px-7" id="hero-get-started">
                <Link href="/signup">
                  Start free trial
                  <ArrowRight aria-hidden="true" className="transition-transform group-hover:translate-x-1" />
                </Link>
              </Button>
              <Button asChild variant="outline" size="lg" className="h-12 px-5 sm:px-7">
                <a href="#product-demo">See the demo</a>
              </Button>
            </div>
          </div>

          <div className="min-w-0 lg:rounded-[36px] lg:border lg:border-border lg:bg-secondary lg:px-6 lg:pt-6 lg:pb-3">
            <div className="mx-auto w-full max-w-[350px] lg:max-w-[520px]">
              <ProductPhonePreview id="home-product-scene" />
            </div>
          </div>
        </div>

        <dl className="mt-7 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:mt-10">
          {stats.map((stat) => (
            <div key={stat.label} className="rounded-[20px] border border-border bg-card px-4 py-4 sm:px-5">
              <dt className="text-sm text-muted-foreground">{stat.label}</dt>
              <dd className="mt-1 font-display text-2xl text-brand sm:text-3xl">{stat.value}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section id="product-demo" aria-labelledby="product-demo-title" className="scroll-mt-24 bg-secondary/55 py-16 lg:py-20">
        <div className="mx-auto grid max-w-[1320px] items-center gap-7 px-5 sm:px-8 lg:grid-cols-[0.85fr_1.15fr] lg:gap-12 lg:px-10">
          <div>
            <h2 id="product-demo-title" className="font-display text-4xl leading-tight sm:text-5xl">
              See how a <span className="text-brand">sourced answer</span> works.
            </h2>
            <p className="mt-4 max-w-sm leading-relaxed text-muted-foreground">
              Follow a visitor asking a question and getting an answer from the setup guide.
            </p>
          </div>
          <div className="mx-auto w-full min-w-0 max-w-[600px]">
            <HeroChatDemo />
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section id="features" className="scroll-mt-24 relative z-10 border-t border-foreground/10 py-24 lg:py-32">
        <div className="mx-auto max-w-[1320px] px-6 lg:px-12">
          <div className="mb-16 max-w-3xl">
            <p className="mb-4 font-mono text-xs tracking-[0.2em] text-muted-foreground uppercase">
              Capabilities
            </p>
            <h2 className="font-display text-4xl leading-[1.05] tracking-tight sm:text-5xl lg:text-6xl">
              Everything you need.
              <br />
              <span className="text-muted-foreground">Nothing you don&apos;t.</span>
            </h2>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {capabilities.map((item) => (
              <article
                key={item.title}
                className="rounded-[24px] border border-border bg-card p-6 sm:p-8"
              >
                <div className="mb-5 grid size-11 place-items-center rounded-[14px] bg-brand-surface text-brand">
                  <item.icon aria-hidden="true" className="size-5" />
                </div>
                <h3 className="mb-3 font-display text-2xl tracking-tight sm:text-3xl">{item.title}</h3>
                <p className="max-w-md text-sm leading-relaxed text-muted-foreground sm:text-base">
                  {item.copy}
                </p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Process */}
      <section id="how-it-works" className="scroll-mt-24 relative z-10 border-t border-foreground/10 bg-secondary/40 py-24 lg:py-32">
        <div className="mx-auto max-w-[1320px] px-6 lg:px-12">
          <div className="mb-16 grid gap-8 lg:grid-cols-2 lg:items-end">
            <div>
              <p className="mb-4 font-mono text-xs tracking-[0.2em] text-muted-foreground uppercase">
                Process
              </p>
              <h2 className="font-display text-4xl leading-[1.05] tracking-tight sm:text-5xl lg:text-6xl">
                Three steps.
                <br />
                <span className="text-muted-foreground">Infinite answers.</span>
              </h2>
            </div>
            <p className="max-w-md text-muted-foreground lg:justify-self-end">
              From empty site to live AI support without standing up a vector search team.
            </p>
          </div>

          <div className="grid gap-6 lg:grid-cols-[1fr_1.1fr]">
            <div className="space-y-6">
              {steps.map((step) => (
                <article
                  key={step.roman}
                  className="border-t border-foreground/10 pt-6 first:border-t-0 first:pt-0"
                >
                  <div className="mb-3 flex items-baseline gap-4">
                    <span className="font-mono text-sm text-muted-foreground">{step.roman}</span>
                    <h3 className="font-display text-2xl tracking-tight">{step.title}</h3>
                  </div>
                  <p className="max-w-md pl-10 text-sm leading-relaxed text-muted-foreground">
                    {step.copy}
                  </p>
                </article>
              ))}
            </div>

            <div className="overflow-hidden rounded-[24px] border border-border bg-card text-foreground">
              <div className="flex items-center justify-between border-b border-border px-5 py-3">
                <span className="font-mono text-xs text-muted-foreground">layout.html</span>
                <span className="inline-flex items-center gap-2 font-mono text-[10px] tracking-wider text-brand uppercase">
                  <span className="h-1.5 w-1.5 rounded-full bg-brand" />
                  Ready
                </span>
              </div>
              <pre className="overflow-x-auto p-5 font-mono text-[13px] leading-relaxed text-foreground">
{widgetEmbedSnippet}
              </pre>
            </div>
          </div>
        </div>
      </section>

      {/* RAG Infrastructure */}
      <section id="rag" className="relative z-10 border-t border-foreground/10 py-24 lg:py-32">
        <div className="mx-auto max-w-[1320px] px-6 lg:px-12">
          <div className="mb-16 max-w-3xl">
            <p className="mb-4 font-mono text-xs tracking-[0.2em] text-muted-foreground uppercase">
              Infrastructure
            </p>
            <h2 className="font-display text-4xl leading-[1.05] tracking-tight sm:text-5xl lg:text-6xl">
              Production RAG
              <br />
              <span className="text-muted-foreground">by default.</span>
            </h2>
            <p className="mt-6 max-w-2xl text-lg text-muted-foreground">
              Chunking, embeddings, vector search, incremental sync, and prompt construction —
              engineered so you ship grounded answers on day one.
            </p>
          </div>

          <div className="mb-12 grid gap-6 sm:grid-cols-3">
            {[
              { value: "1,000", label: "Token chunks" },
              { value: "0.75", label: "Confidence threshold" },
              { value: "Top-5", label: "Similarity retrieval" },
            ].map((stat) => (
              <div key={stat.label} className="border-t border-foreground/15 pt-5">
                <p className="font-display text-4xl tracking-tight lg:text-5xl">{stat.value}</p>
                <p className="mt-2 text-sm text-muted-foreground">{stat.label}</p>
              </div>
            ))}
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {ragPipeline.map((step) => (
              <div
                key={step.label}
                className="flex items-center gap-4 rounded-[20px] border border-border bg-card px-5 py-4"
              >
                <div className="grid h-10 w-10 place-items-center rounded-[12px] bg-brand-surface text-brand">
                  <step.icon className="h-4 w-4" />
                </div>
                <div>
                  <p className="text-sm font-medium">{step.label}</p>
                  <p className="font-mono text-xs text-muted-foreground">{step.sub}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Integrations */}
      <section className="relative z-10 border-t border-foreground/10 py-20">
        <div className="mx-auto mb-12 max-w-[1320px] px-6 text-center lg:px-12">
          <p className="mb-4 font-mono text-xs tracking-[0.2em] text-muted-foreground uppercase">
            Integrations
          </p>
          <h2 className="font-display text-4xl tracking-tight sm:text-5xl">
            Works with everything
            <br />
            <span className="text-muted-foreground">you already use.</span>
          </h2>
        </div>
        <ul className="mx-auto flex max-w-[1040px] flex-wrap justify-center gap-3 px-5">
          {integrations.map((name) => (
            <li key={name} className="rounded-full border border-border bg-card px-5 py-2.5 text-sm font-medium">
              {name}
            </li>
          ))}
        </ul>
      </section>

      {/* Security */}
      <section id="security" className="scroll-mt-24 relative z-10 border-t border-foreground/10 py-24 lg:py-32">
        <div className="mx-auto max-w-[1320px] px-6 lg:px-12">
          <div className="mb-16 grid gap-8 lg:grid-cols-2">
            <div>
              <p className="mb-4 font-mono text-xs tracking-[0.2em] text-muted-foreground uppercase">
                Security
              </p>
              <h2 className="font-display text-4xl leading-[1.05] tracking-tight sm:text-5xl lg:text-6xl">
                Trust is
                <br />
                <span className="text-muted-foreground">non-negotiable.</span>
              </h2>
            </div>
            <p className="max-w-md self-end text-muted-foreground lg:justify-self-end">
              Enterprise-minded security is built into every layer — from infrastructure to the
              widget your visitors see.
            </p>
          </div>

          <div className="mb-10 flex flex-wrap gap-3">
            {["Encryption", "API keys", "Tenant isolation", "TLS 1.3", "Auth routes"].map(
              (badge) => (
                <span
                  key={badge}
                  className="inline-flex items-center gap-2 border border-foreground/15 px-4 py-2 font-mono text-xs tracking-wider uppercase"
                >
                  <Shield className="h-3.5 w-3.5" />
                  {badge}
                </span>
              )
            )}
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {securityItems.map((item) => (
              <article key={item.title} className="rounded-[24px] border border-border bg-card p-6 sm:p-8">
                <Lock className="mb-6 h-5 w-5 text-foreground/50" />
                <h3 className="mb-3 font-display text-2xl tracking-tight">{item.title}</h3>
                <p className="text-sm leading-relaxed text-muted-foreground">{item.copy}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Testimonials */}
      <section className="relative z-10 border-t border-foreground/10 py-24 lg:py-32">
        <div className="mx-auto max-w-[1320px] px-6 lg:px-12">
          <div className="mb-12 flex items-end justify-between gap-6">
            <div>
              <p className="mb-4 font-mono text-xs tracking-[0.2em] text-muted-foreground uppercase">
                What people say
              </p>
              <p className="font-mono text-sm text-muted-foreground">
                {String(testimonialIndex + 1).padStart(2, "0")} /{" "}
                {String(testimonials.length).padStart(2, "0")}
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                aria-label="Previous testimonial"
                onClick={() =>
                  setTestimonialIndex((i) => (i - 1 + testimonials.length) % testimonials.length)
                }
                className="grid h-10 w-10 place-items-center rounded-full border border-border bg-card transition hover:bg-secondary"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <button
                type="button"
                aria-label="Next testimonial"
                onClick={() => setTestimonialIndex((i) => (i + 1) % testimonials.length)}
                className="grid h-10 w-10 place-items-center rounded-full border border-border bg-card transition hover:bg-secondary"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>

          <blockquote className="max-w-4xl">
            <p className="font-display text-3xl leading-[1.15] tracking-tight sm:text-4xl lg:text-5xl">
              &ldquo;{activeTestimonial.quote}&rdquo;
            </p>
            <div className="mt-10 flex flex-wrap items-center gap-6">
              <div className="grid h-12 w-12 place-items-center rounded-full bg-primary font-display text-lg text-primary-foreground">
                {activeTestimonial.name.charAt(0)}
              </div>
              <div>
                <p className="font-medium">{activeTestimonial.name}</p>
                <p className="text-sm text-muted-foreground">{activeTestimonial.role}</p>
              </div>
              <div className="rounded-[16px] border border-border bg-card px-5 py-3 sm:ml-auto">
                <p className="font-mono text-[10px] tracking-wider text-muted-foreground uppercase">
                  Key Result
                </p>
                <p className="mt-1 text-sm font-medium">{activeTestimonial.result}</p>
              </div>
            </div>
          </blockquote>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="relative z-10 border-t border-foreground/10 bg-secondary/30 py-24 lg:py-32">
        <div className="mx-auto max-w-[1320px] px-6 lg:px-12">
          <div className="mb-16 text-center">
            <p className="mb-4 font-mono text-xs tracking-[0.2em] text-muted-foreground uppercase">
              Pricing
            </p>
            <h2 className="font-display text-4xl leading-[1.05] tracking-tight sm:text-5xl lg:text-6xl">
              Simple, transparent
              <br />
              <span className="text-muted-foreground">pricing</span>
            </h2>
            <p className="mx-auto mt-5 max-w-xl text-muted-foreground">
              Start free and scale as you grow. No hidden fees, no surprises.
            </p>
          </div>

          <div className="grid items-stretch gap-5 lg:grid-cols-3 lg:gap-6">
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
                <h3 className="font-display text-3xl tracking-tight">{plan.name}</h3>
                <p className="mt-2 text-sm text-muted-foreground">{plan.description}</p>
                <p className="mt-8 font-display text-4xl tracking-tight">
                  {formatPlanPrice(plan)}
                  {plan.isPaid && (
                    <span className="ml-1 font-sans text-base text-muted-foreground">/month</span>
                  )}
                </p>
                <ul className="mt-8 flex-1 space-y-3">
                  {plan.features.map((feature) => (
                    <li key={feature} className="flex items-start gap-3 text-sm">
                      <Check className="mt-0.5 h-4 w-4 shrink-0" />
                      {feature}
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
                  <Link href="/signup">{plan.isPaid ? "Start trial" : "Start free"}</Link>
                </Button>
              </article>
            ))}
          </div>

          <p className="mt-8 text-center text-sm text-muted-foreground">
            All plans include HTTPS, knowledge sync, and dashboard analytics.{" "}
            <Link href="/plans" className="underline underline-offset-4 hover:text-foreground">
              Compare all features
            </Link>
          </p>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="relative z-10 border-t border-foreground/10 py-24 lg:py-32">
        <div className="mx-auto max-w-[1320px] px-6 lg:px-12">
          <div className="mb-14 max-w-2xl">
            <p className="mb-4 font-mono text-xs tracking-[0.2em] text-muted-foreground uppercase">
              FAQ
            </p>
            <h2 className="font-display text-4xl tracking-tight sm:text-5xl">
              Got questions?
              <br />
              <span className="text-muted-foreground">We&apos;ve got answers.</span>
            </h2>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            {faqs.map((item) => (
              <article key={item.q} className="rounded-[24px] border border-border bg-card p-6 sm:p-8">
                <h3 className="font-display text-xl tracking-tight">{item.q}</h3>
                <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{item.a}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="relative z-10 border-t border-foreground/10 py-24 lg:py-32">
        <div className="mx-auto max-w-[1320px] px-6 text-center lg:px-12">
          <h2 className="font-display text-4xl leading-[1.05] tracking-tight sm:text-5xl lg:text-7xl">
            Ready to build
            <br />
            <span className="text-muted-foreground">something great?</span>
          </h2>
          <p className="mx-auto mt-6 max-w-xl text-lg text-muted-foreground">
            Join teams shipping faster support with BotWebAI. Start free, scale infinitely.
          </p>
          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <Button
              asChild
              size="lg"
              className="h-12 rounded-full bg-primary px-8 text-primary-foreground hover:bg-primary/90"
              id="cta-get-started"
            >
              <Link href="/signup">Start building free</Link>
            </Button>
            <Button
              asChild
              variant="outline"
              size="lg"
              className="h-12 rounded-full border-foreground/20 px-8"
              id="cta-view-demo"
            >
              <Link href="/contact">Talk to sales</Link>
            </Button>
          </div>
          <p className="mt-6 font-mono text-xs tracking-wider text-muted-foreground uppercase">
            No credit card required
          </p>
        </div>
      </section>

      <MarketingFooter />
    </div>
  );
}
