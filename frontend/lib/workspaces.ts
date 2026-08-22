/**
 * TanStack Query hooks for workspace operations.
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "./apiClient";
import { useAuthStore } from "@/stores/useAuthStore";

export interface WorkspaceResponse {
  id: string;
  name: string;
  slug: string;
  created_at: string;
}

export function useWorkspaces() {
  const { isAuthenticated } = useAuthStore();

  return useQuery({
    queryKey: ["workspaces"],
    queryFn: async (): Promise<WorkspaceResponse[]> => {
      const { data } = await apiClient.get<WorkspaceResponse[]>("/workspaces");
      return data;
    },
    enabled: isAuthenticated(),
    staleTime: 1000 * 60 * 2,
  });
}

export function useCreateWorkspace() {
  const qc = useQueryClient();

  return useMutation({
    mutationFn: async (name: string): Promise<WorkspaceResponse> => {
      const { data } = await apiClient.post<WorkspaceResponse>("/workspaces", { name });
      return data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["workspaces"] });
    },
  });
}
