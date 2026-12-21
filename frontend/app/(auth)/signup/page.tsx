"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import {
  authInputClass,
  AuthEmailDivider,
  AuthGoogleButton,
  AuthNotice,
  AuthPasswordInput,
  AuthSubmitButton,
} from "@/components/auth/AuthFormControls";
import { AuthPageShell } from "@/components/auth/AuthPageShell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { signIn } from "@/lib/auth-client";
import { redirectAfterAuth } from "@/lib/auth-redirect";
import { preloadGoogleSignIn, signInWithGooglePopup } from "@/lib/auth-social-popup";

type Step = "form" | "otp";

export default function SignupPage() {
  const router = useRouter();
  const [step, setStep] = useState<Step>("form");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [verificationEmail, setVerificationEmail] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);
  const [resendLoading, setResendLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const [resendCooldown, setResendCooldown] = useState(0);
  const emailRef = useRef<HTMLInputElement>(null);
  const otpRef = useRef<HTMLInputElement>(null);
  const cooldownRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    preloadGoogleSignIn();
  }, []);

  useEffect(() => {
    return () => {
      if (cooldownRef.current) clearInterval(cooldownRef.current);
    };
  }, []);

  useEffect(() => {
    if (step === "otp") {
      otpRef.current?.focus();
    } else if (verificationEmail) {
      emailRef.current?.focus();
    }
  }, [step, verificationEmail]);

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

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);

    if (password.length < 8) {
      setError("Password must be at least 8 characters");
      setLoading(false);
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match");
      setLoading(false);
      return;
    }

    try {
      const response = await fetch("/api/auth/otp/signup/request", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, email, password }),
      });
      const data = await response.json();

      if (!response.ok) {
        setError(data.error || "Signup failed");
        return;
      }

      setStep("otp");
      setVerificationEmail(data.email || email);
      startResendCooldown();
    } catch {
      setError("Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);

    try {
      const response = await fetch("/api/auth/otp/signup/verify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, otp }),
      });
      const data = await response.json();

      if (!response.ok) {
        setError(data.error || "Invalid verification code");
        return;
      }

      const result = await signIn.email({ email, password });
      if (result.error) {
        setError(result.error.message || "Account created, but sign-in failed. Please log in.");
        router.push("/login");
        return;
      }

      redirectAfterAuth("/dashboard");
      return;
    } catch {
      setError("Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleResendOtp = async () => {
    if (resendCooldown > 0 || resendLoading) return;
    setError("");
    setInfo("");
    setResendLoading(true);
    try {
      const response = await fetch("/api/auth/otp/signup/resend", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      const data = await response.json();
      if (!response.ok) {
        setError(data.error || "Failed to resend code");
        return;
      }
      setInfo("A new verification code has been sent");
      startResendCooldown();
    } catch {
      setError("Failed to resend code. Please try again.");
    } finally {
      setResendLoading(false);
    }
  };

  const handleGoogleSignup = async () => {
    if (googleLoading) return;
    setError("");
    setGoogleLoading(true);
    try {
      await signInWithGooglePopup({
        onSuccess: () => {
          redirectAfterAuth("/dashboard");
        },
        onError: (message) => {
          setGoogleLoading(false);
          setError(message || "Google signup failed. Please try again.");
        },
      });
    } catch {
      setGoogleLoading(false);
      setError("Google signup failed. Please try again.");
    }
  };

  function changeEmail() {
    setStep("form");
    setOtp("");
    setError("");
    setInfo("");
  }

  const enteringDetails = step === "form";
  const busy = loading || googleLoading;
  const verificationBusy = loading || resendLoading;

  return (
    <AuthPageShell
      title={enteringDetails ? "Create your account" : "Verify your email"}
      description={enteringDetails ? "Set up an assistant for your website." : (
        <>
          Enter the 6-digit code we sent to{" "}
          <strong className="font-medium wrap-anywhere text-foreground">{verificationEmail}</strong>.
        </>
      )}
      alternate={{ href: "/login", label: "Log in" }}
      showMobilePreview={enteringDetails}
    >
      {enteringDetails ? (
        <div className="space-y-5">
          <AuthGoogleButton label="Sign up with Google" loading={googleLoading} disabled={busy} onClick={handleGoogleSignup} />
          <AuthEmailDivider />
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="name">Full name</Label>
              <Input
                id="name"
                name="name"
                type="text"
                autoComplete="name"
                placeholder="Your name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                required
                className={authInputClass}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="email">Email address</Label>
              <Input
                ref={emailRef}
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

            <div className="grid gap-4 min-[380px]:grid-cols-2 min-[380px]:gap-x-3">
              <div className="space-y-2">
                <Label htmlFor="password">Password</Label>
                <AuthPasswordInput
                  id="password"
                  name="password"
                  autoComplete="new-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  aria-describedby="password-requirement"
                  minLength={8}
                  required
                />
                <p id="password-requirement" className="text-xs text-muted-foreground">
                  Use at least 8 characters.
                </p>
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

            <AuthNotice error={error} />
            <AuthSubmitButton loading={loading} disabled={busy} pendingLabel="Sending code…">
              Continue
            </AuthSubmitButton>
          </form>
        </div>
      ) : (
        <form onSubmit={handleVerifyOtp} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="otp">Verification code</Label>
            <Input
              ref={otpRef}
              id="otp"
              name="otp"
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              placeholder="000000"
              value={otp}
              onChange={(event) => setOtp(event.target.value.replace(/\D/g, "").slice(0, 6))}
              maxLength={6}
              required
              className={`${authInputClass} h-14 text-center font-mono text-xl tracking-[0.4em] sm:text-xl`}
            />
          </div>

          <AuthNotice error={error} status={info} />
          <AuthSubmitButton loading={loading} disabled={verificationBusy || otp.length !== 6} pendingLabel="Verifying…">
            Verify and create account
          </AuthSubmitButton>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <Button
              variant="ghost"
              type="button"
              disabled={verificationBusy}
              onClick={changeEmail}
              className="h-10 gap-1.5 rounded-lg px-2.5 text-muted-foreground"
            >
              <ArrowLeft aria-hidden="true" />
              Change email
            </Button>
            <Button
              variant="ghost"
              type="button"
              disabled={verificationBusy || resendCooldown > 0}
              onClick={handleResendOtp}
              className="h-10 rounded-lg px-2.5 text-brand"
            >
              {resendLoading
                ? "Sending…"
                : resendCooldown > 0
                  ? `Resend in ${resendCooldown}s`
                  : "Resend code"}
            </Button>
          </div>
        </form>
      )}
    </AuthPageShell>
  );
}
