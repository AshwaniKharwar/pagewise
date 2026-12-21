"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  authInputClass,
  AuthEmailDivider,
  AuthGoogleButton,
  AuthNotice,
  AuthPasswordInput,
  AuthSubmitButton,
} from "@/components/auth/AuthFormControls";
import { AuthPageShell } from "@/components/auth/AuthPageShell";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { authClient, signIn } from "@/lib/auth-client";
import { getPostAuthPath, redirectAfterAuth } from "@/lib/auth-redirect";
import { preloadGoogleSignIn, signInWithGooglePopup } from "@/lib/auth-social-popup";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);

  useEffect(() => {
    preloadGoogleSignIn();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      const result = await signIn.email({
        email,
        password,
      });

      if (result.error) {
        setError(result.error.message || "Login failed");
        setLoading(false);
      } else {
        // Hard navigate so the new session cookie is picked up reliably
        redirectAfterAuth(getPostAuthPath(result.data?.user?.role));
      }
    } catch {
      setError("Something went wrong. Please try again.");
      setLoading(false);
    }
  };

  const handleGoogleLogin = async () => {
    if (googleLoading) return;
    setError("");
    setGoogleLoading(true);
    try {
      await signInWithGooglePopup({
        onSuccess: async () => {
          // Full reload avoids soft-nav races after Google popup OAuth
          const { data } = await authClient.getSession();
          redirectAfterAuth(getPostAuthPath(data?.user?.role));
        },
        onError: (message) => {
          setGoogleLoading(false);
          setError(message || "Google login failed. Please try again.");
        },
      });
    } catch {
      setGoogleLoading(false);
      setError("Google login failed. Please try again.");
    }
  };

  const busy = loading || googleLoading;

  return (
    <AuthPageShell
      title="Welcome back"
      description="Log in to manage your assistants and conversations."
      alternate={{ href: "/signup", label: "Create account" }}
    >
      <div className="space-y-5">
        <AuthGoogleButton label="Log in with Google" loading={googleLoading} disabled={busy} onClick={handleGoogleLogin} />
        <AuthEmailDivider />
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="email">Email address</Label>
            <Input
              id="email"
              name="email"
              type="email"
              autoComplete="username"
              placeholder="name@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
              className={authInputClass}
            />
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between gap-3">
              <Label htmlFor="password">Password</Label>
              <Link href="/forgot-password" className="rounded text-xs font-medium text-brand underline-offset-4 hover:underline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring">
                Forgot password?
              </Link>
            </div>
            <AuthPasswordInput
              id="password"
              name="password"
              autoComplete="current-password"
              placeholder="Enter your password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </div>

          <AuthNotice error={error} />
          <AuthSubmitButton loading={loading} disabled={busy} pendingLabel="Logging in…">
            Log in
          </AuthSubmitButton>
        </form>
      </div>
    </AuthPageShell>
  );
}
