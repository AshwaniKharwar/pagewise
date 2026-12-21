"use client";

import { useState, type ComponentProps, type ReactNode } from "react";
import { ArrowRight, CircleAlert, CircleCheck, Eye, EyeOff, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

export const authInputClass = "h-11 rounded-[14px] border-border bg-card px-3.5 text-base shadow-none placeholder:text-muted-foreground/85 focus-visible:border-ring sm:text-sm";

export function AuthPasswordInput({
  fieldName = "password",
  className,
  ...props
}: Omit<ComponentProps<typeof Input>, "type"> & { fieldName?: string }) {
  const [visible, setVisible] = useState(false);
  const Icon = visible ? EyeOff : Eye;

  return (
    <div className="relative">
      <Input {...props} type={visible ? "text" : "password"} className={cn(authInputClass, "pr-12", className)} />
      <button
        type="button"
        aria-controls={props.id}
        aria-label={`${visible ? "Hide" : "Show"} ${fieldName}`}
        onClick={() => setVisible((current) => !current)}
        className="absolute inset-y-0 right-0 grid w-11 cursor-pointer place-items-center rounded-[14px] text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring"
      >
        <Icon aria-hidden="true" className="size-[18px]" />
      </button>
    </div>
  );
}

export function AuthGoogleButton({
  label,
  loading,
  disabled,
  onClick,
}: { label: string; loading: boolean; disabled: boolean; onClick: () => void }) {
  return (
    <Button
      type="button"
      variant="outline"
      disabled={disabled}
      aria-busy={loading}
      onClick={onClick}
      className="h-11 w-full rounded-full border-border bg-card font-semibold shadow-none"
    >
      {loading ? (
        <Loader2 aria-hidden="true" className="motion-safe:animate-spin" />
      ) : (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z" fill="#4285F4" />
          <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853" />
          <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z" fill="#FBBC05" />
          <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335" />
        </svg>
      )}
      {loading ? "Connecting to Google…" : label}
    </Button>
  );
}

export function AuthEmailDivider() {
  return (
    <div className="flex items-center gap-3 text-xs text-muted-foreground before:h-px before:flex-1 before:bg-border after:h-px after:flex-1 after:bg-border">
      or use email
    </div>
  );
}

export function AuthSubmitButton({
  children,
  pendingLabel,
  loading,
  disabled,
}: { children: ReactNode; pendingLabel: string; loading: boolean; disabled: boolean }) {
  return (
    <Button type="submit" aria-busy={loading} disabled={disabled} className="h-12 w-full rounded-full font-semibold shadow-sm">
      {loading && <Loader2 aria-hidden="true" className="motion-safe:animate-spin" />}
      {loading ? pendingLabel : children}
      {!loading && <ArrowRight aria-hidden="true" />}
    </Button>
  );
}

export function AuthNotice({ error, status }: { error: string; status?: string }) {
  if (error) {
    return (
      <div role="alert" className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-3 py-2.5 text-sm leading-relaxed wrap-anywhere text-red-800 dark:border-red-400/30 dark:bg-red-950/55 dark:text-red-200">
        <CircleAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
        {error}
      </div>
    );
  }

  if (!status) return null;

  return (
    <div role="status" className="flex items-start gap-2.5 rounded-xl border border-border bg-brand-surface px-3 py-2.5 text-sm leading-relaxed wrap-anywhere text-foreground">
      <CircleCheck aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-primary" />
      {status}
    </div>
  );
}
