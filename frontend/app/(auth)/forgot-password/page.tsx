"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { AuthNotice, AuthPasswordInput, AuthSubmitButton, authInputClass } from "@/components/auth/AuthFormControls";
import { AuthPageShell } from "@/components/auth/AuthPageShell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { authClient } from "@/lib/auth-client";

type Step = "email" | "reset";

export default function ForgotPasswordPage() {
  const router = useRouter();
  const [step, setStep] = useState<Step>("email");
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);
  const [resendLoading, setResendLoading] = useState(false);
  const [resendCooldown, setResendCooldown] = useState(0);
  const otpRef = useRef<HTMLInputElement>(null);
  const cooldownRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    return () => {
      if (cooldownRef.current) clearInterval(cooldownRef.current);
    };
  }, []);

  useEffect(() => {
    if (step === "reset") otpRef.current?.focus();
  }, [step]);

  const startResendCooldown = (seconds = 60) => {
    setResendCooldown(seconds);
    if (cooldownRef.current) clearInterval(cooldownRef.current);
    cooldownRef.current = setInterval(() => {
      setResendCooldown((prev) => {
        if (prev <= 1) {
          if (cooldownRef.current) clearInterval(cooldownRef.current);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
  };

  const requestOtp = async (targetEmail: string) => {
    const { error: requestError } = await authClient.emailOtp.requestPasswordReset({
      email: targetEmail.trim().toLowerCase(),
    });
    if (requestError) {
      throw new Error(requestError.message || "Failed to send reset code");
    }
  };

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);

    try {
      await requestOtp(email);
      setStep("reset");
      setInfo(`If an account exists for ${email}, a reset code has been sent.`);
      startResendCooldown();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send reset code");
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    if (resendCooldown > 0 || resendLoading) return;
    setError("");
    setInfo("");
    setResendLoading(true);
    try {
      await requestOtp(email);
      setInfo("A new reset code has been sent");
      startResendCooldown();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resend code");
    } finally {
      setResendLoading(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setInfo("");

    if (password.length < 8) {
      setError("Password must be at least 8 characters");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match");
      return;
    }

    setLoading(true);
    try {
      const { error: resetError } = await authClient.emailOtp.resetPassword({
        email: email.trim().toLowerCase(),
        otp,
        password,
      });

      if (resetError) {
        setError(resetError.message || "Failed to reset password");
        return;
      }

      setInfo("Password updated. Redirecting to login...");
      setTimeout(() => router.push("/login"), 900);
    } catch {
      setError("Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const requesting = step === "email";
  const busy = loading || resendLoading;

  function changeEmail() {
    setStep("email");
    setOtp("");
    setPassword("");
    setConfirmPassword("");
    setError("");
    setInfo("");
  }

  return (
    <AuthPageShell
      title={requesting ? "Forgot password" : "Reset your password"}
      description={requesting ? "Enter your email and we’ll send a one-time code." : "Enter the code from your email and choose a new password."}
      alternate={{ href: "/login", label: "Log in" }}
      showMobilePreview={requesting}
    >
      {requesting ? (
        <form onSubmit={handleRequest} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="email">Email address</Label>
            <Input
              id="email"
              name="email"
              type="email"
              autoComplete="email"
              placeholder="name@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
              className={authInputClass}
            />
          </div>
          <AuthNotice error={error} />
          <AuthSubmitButton loading={loading} disabled={busy} pendingLabel="Sending code…">Send reset code</AuthSubmitButton>
        </form>
      ) : (
        <form onSubmit={handleReset} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="otp">Reset code</Label>
            <Input
              id="otp"
              name="otp"
              ref={otpRef}
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              placeholder="000000"
              value={otp}
              onChange={(event) => setOtp(event.target.value.replace(/\D/g, "").slice(0, 6))}
              required
              maxLength={6}
              className={`${authInputClass} h-14 text-center font-mono text-xl tracking-[0.4em] sm:text-xl`}
            />
          </div>
          <div className="grid gap-4 min-[380px]:grid-cols-2 min-[380px]:gap-x-3">
            <div className="space-y-2">
              <Label htmlFor="password">New password</Label>
              <AuthPasswordInput
                id="password"
                name="password"
                autoComplete="new-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                aria-describedby="reset-password-requirement"
                minLength={8}
                required
              />
              <p id="reset-password-requirement" className="text-xs text-muted-foreground">Use at least 8 characters.</p>
            </div>
            <div className="space-y-2">
              <Label htmlFor="confirmPassword">Confirm password</Label>
              <AuthPasswordInput
                id="confirmPassword"
                name="confirm-password"
                fieldName="confirmation password"
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                minLength={8}
                required
              />
            </div>
          </div>
          <AuthNotice error={error} status={info} />
          <AuthSubmitButton loading={loading} disabled={busy || otp.length !== 6} pendingLabel="Updating password…">
            Update password
          </AuthSubmitButton>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <Button type="button" variant="ghost" className="h-10 px-2.5 text-muted-foreground" disabled={busy} onClick={changeEmail}>
              <ArrowLeft aria-hidden="true" /> Change email
            </Button>
            <Button type="button" variant="ghost" className="h-10 px-2.5 text-brand" disabled={busy || resendCooldown > 0} onClick={handleResend}>
              {resendLoading ? "Sending…" : resendCooldown > 0 ? `Resend in ${resendCooldown}s` : "Resend code"}
            </Button>
          </div>
        </form>
      )}
    </AuthPageShell>
  );
}
