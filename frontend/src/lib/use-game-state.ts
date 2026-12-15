"use client";

import { useAuth } from "@clerk/nextjs";
import { useQuery } from "@tanstack/react-query";
import { useMemo } from "react";
import { createApi } from "./api";

export const stateKey = ["state"] as const;

/** The Pip API client, wired to the current user's Clerk session. */
export function useApi() {
  const { getToken } = useAuth();
  return useMemo(() => createApi(() => getToken()), [getToken]);
}

/**
 * The one source of truth for the game screen.
 *
 * Opening the app calls POST /api/refresh, which applies any missed days and
 * returns the fresh state in a single round trip. TanStack Query caches the
 * result; later actions (complete a task, add one) will write the state they
 * get back straight into this same cache.
 */
export function useGameState() {
  const { isLoaded, isSignedIn } = useAuth();
  const api = useApi();

  return useQuery({
    queryKey: stateKey,
    queryFn: api.refresh,
    enabled: isLoaded && isSignedIn === true,
  });
}
