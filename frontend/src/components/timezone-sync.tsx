"use client";

import { useAuth } from "@clerk/nextjs";
import { useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { stateKey, useApi } from "@/lib/use-game-state";

/**
 * Days roll over at local midnight, so the server needs the user's timezone.
 * On sign-in we compare the browser's timezone with the saved one and update
 * it if they differ, then refresh the state because "today" may have changed.
 * Best effort: a failure here must never break the app, so errors are ignored.
 */
export function TimezoneSync() {
  const { isLoaded, isSignedIn } = useAuth();
  const api = useApi();
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!isLoaded || !isSignedIn) return;
    let cancelled = false;

    (async () => {
      const browserZone = Intl.DateTimeFormat().resolvedOptions().timeZone;
      if (!browserZone) return;
      const me = await api.me();
      if (cancelled || me.timezone === browserZone) return;
      await api.setTimezone(browserZone);
      await queryClient.invalidateQueries({ queryKey: stateKey });
    })().catch(() => {});

    return () => {
      cancelled = true;
    };
  }, [isLoaded, isSignedIn, api, queryClient]);

  return null;
}
