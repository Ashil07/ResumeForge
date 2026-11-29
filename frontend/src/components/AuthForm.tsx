"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { api, auth, json } from "@/lib/api";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const isLogin = mode === "login";

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (!isLogin) {
        await api("/auth/register", { method: "POST", body: json({ email, password }) });
      }
      const { access_token } = await api<{ access_token: string }>("/auth/login", {
        method: "POST",
        body: json({ email, password }),
      });
      auth.setToken(access_token);
      router.replace(isLogin ? "/dashboard" : "/profile");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto mt-6 max-w-sm sm:mt-14">
      <h1 className="h-page">{isLogin ? "Welcome back" : "Start your career profile"}</h1>
      <p className="mt-2 text-[var(--muted)]">
        {isLogin
          ? "Sign in to tailor your next application."
          : "One profile of everything you've done. Every tailored resume is built from it."}
      </p>
      <form onSubmit={submit} className="mt-8 space-y-5">
        <label className="block text-sm font-medium">
          Email
          <input
            className="input mt-1.5"
            type="email"
            autoComplete="email"
            inputMode="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label className="block text-sm font-medium">
          Password
          <input
            className="input mt-1.5"
            type="password"
            autoComplete={isLogin ? "current-password" : "new-password"}
            minLength={isLogin ? undefined : 8}
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          {!isLogin && <span className="mt-1.5 block text-xs font-normal text-[var(--muted)]">At least 8 characters.</span>}
        </label>
        {error && (
          <p role="alert" className="text-sm text-[var(--danger)]">
            {error}
          </p>
        )}
        <button className="btn w-full" disabled={busy}>
          {busy ? (isLogin ? "Signing in…" : "Creating account…") : isLogin ? "Sign in" : "Create account"}
        </button>
      </form>
      <p className="mt-6 text-sm text-[var(--muted)]">
        {isLogin ? "New to ResumeForge? " : "Already have an account? "}
        <Link className="link" href={isLogin ? "/register" : "/login"}>
          {isLogin ? "Create an account" : "Sign in"}
        </Link>
      </p>
    </div>
  );
}
