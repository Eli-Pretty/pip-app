"use client";

import { useAuth } from "@clerk/nextjs";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { Api } from "./api";
import type { DeleteScope, GameState, NewTask, UpgradeKey } from "./types";
import { stateKey, useApi } from "./use-game-state";

export const tasksKey = ["tasks"] as const;

/** Every running task, for the full list screen. */
export function useTasks() {
  const { isLoaded, isSignedIn } = useAuth();
  const api = useApi();
  return useQuery({
    queryKey: tasksKey,
    queryFn: api.tasks,
    enabled: isLoaded && isSignedIn === true,
  });
}

/**
 * Every action returns the whole new game state, so success always does the
 * same two things: put that state in the cache (the screen updates at once,
 * with no second request) and mark the task list stale.
 */
function useStateMutation<Vars>(call: (api: Api, vars: Vars) => Promise<GameState>) {
  const api = useApi();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (vars: Vars) => call(api, vars),
    onSuccess: (state) => {
      queryClient.setQueryData(stateKey, state);
      void queryClient.invalidateQueries({ queryKey: tasksKey });
    },
  });
}

export const useCreateTask = () =>
  useStateMutation((api, task: NewTask) => api.createTask(task));

export const useCompleteOccurrence = () =>
  useStateMutation((api, occurrenceId: number) =>
    api.completeOccurrence(occurrenceId),
  );

export const useResumeTask = () =>
  useStateMutation((api, taskId: number) => api.resumeTask(taskId));

export const useDeleteTask = () =>
  useStateMutation(
    (
      api,
      vars: { taskId: number; scope: DeleteScope; occurrenceId?: number },
    ) => api.deleteTask(vars.taskId, vars.scope, vars.occurrenceId),
  );

export const usePurchaseUpgrade = () =>
  useStateMutation((api, key: UpgradeKey) => api.purchaseUpgrade(key));
