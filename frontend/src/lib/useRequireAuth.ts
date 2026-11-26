"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { auth } from "./api";

/** Redirects to /login when there is no token. Returns true once auth is known. */
export function useRequireAuth(): boolean {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  useEffect(() => {
    if (!auth.getToken()) router.replace("/login");
    else setReady(true);
  }, [router]);
  return ready;
}
