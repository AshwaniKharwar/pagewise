"use client";
import { useState, useEffect } from "react";
type User = {
  id: string;
  name: string;
  email: string;
  role: string;
  image: string | null;
  emailVerified: boolean;
};
type Session = { user: User; session: { id: string; userId: string } };
const sessionEvent = "pagewise:session";
const notify = (_event?: string) =>
  window.dispatchEvent(new Event(sessionEvent));
async function getSession() {
  const res = await fetch("/api/auth/get-session", { cache: "no-store" });
  return { data: res.ok ? ((await res.json()) as Session | null) : null };
}
export function useSession() {
  const [state, set] = useState<{ data: Session | null; isPending: boolean }>({
    data: null,
    isPending: true,
  });
  useEffect(() => {
    let active = true;
    const refresh = () =>
      void getSession()
        .then(({ data }) => {
          if (active) set({ data, isPending: false });
        })
        .catch(() => {
          if (active) set({ data: null, isPending: false });
        });
    refresh();
    window.addEventListener(sessionEvent, refresh);
    return () => {
      active = false;
      window.removeEventListener(sessionEvent, refresh);
    };
  }, []);
  return state;
}
function ask(label: string, secret = true): Promise<string | null> {
  return new Promise((resolve) => {
    const dialog = document.createElement("dialog");
    dialog.style.cssText =
      "margin:auto;padding:24px;max-width:95vw;border-radius:16px;overflow-wrap:anywhere";
    const form = document.createElement("form");
    form.method = "dialog";
    const text = document.createElement("label");
    text.textContent = label;
    const input = document.createElement("input");
    input.type = "password";
    input.required = secret;
    input.hidden = !secret;
    input.style.cssText =
      "display:block;width:100%;border:1px solid gray;margin:12px 0;padding:8px";
    const ok = document.createElement("button");
    ok.textContent = "Continue";
    text.append(input);
    form.append(text, document.createElement("br"), ok);
    dialog.append(form);
    document.body.append(dialog);
    form.onsubmit = () => {
      dialog.returnValue = "ok";
    };
    dialog.onclose = () => {
      resolve(dialog.returnValue === "ok" ? input.value : null);
      dialog.remove();
    };
    ok.value = "ok";
    dialog.showModal();
  });
}
async function post(path: string, payload: Record<string, unknown> = {}) {
  const body = { ...payload };
  for (let i = 0; i < 3; i++) {
    const res = await fetch("/api/auth/" + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) return { error: { message: data.error || data.message } };
    if (data.link) {
      body.password = await ask(
        "Enter your existing password to link Google to your account.",
      );
      if (!body.password) break;
      continue;
    }
    if (data.challenge) {
      body.factor = await ask(
        data.setup
          ? "Save this key in your authenticator and enter the code. " +
              data.setup
          : "Enter your authenticator or recovery code.",
      );
      if (!body.factor) break;
      continue;
    }
    const codes = res.headers.get("X-Recovery-Codes");
    if (codes)
      await ask(
        "Save these single-use recovery codes. " + codes.split(",").join(" "),
        false,
      );
    notify();
    return { data, error: null };
  }
  return { error: { message: "Sign-in cancelled" } };
}
export const signIn = {
  email: (p: Record<string, unknown>) => post("sign-in/email", p),
  social: (p: Record<string, unknown>) => post("sign-in/social", p),
};
export const signOut = () => post("sign-out");
export const authClient = {
  getSession,
  $store: { notify },
  emailOtp: {
    requestPasswordReset: (p: Record<string, unknown>) =>
      post("email-otp/request-password-reset", p),
    resetPassword: (p: Record<string, unknown>) =>
      post("email-otp/reset-password", p),
  },
};
