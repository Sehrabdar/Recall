/**
 * TanStack Query hooks for auth operations.
 */

import { useMutation, useQuery } from "@tanstack/react-query";
import { apiClient } from "./apiClient";
import { useAuthStore } from "@/stores/useAuthStore";
import { useRouter } from "next/navigation";

// ── Types ────────────────────────────────────────────────────────────────────

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface UserResponse {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_verified: boolean;
}

export interface RegisterPayload {
  email: string;
  password: string;
  full_name: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

// ── Mutations ────────────────────────────────────────────────────────────────

export function useRegister() {
  const { setTokens } = useAuthStore();
  const router = useRouter();

  return useMutation({
    mutationFn: async (payload: RegisterPayload): Promise<TokenResponse> => {
      const { data } = await apiClient.post<TokenResponse>("/auth/register", payload);
      return data;
    },
    onSuccess: (data) => {
      setTokens(data.access_token, data.refresh_token);
      router.push("/dashboard");
    },
  });
}

export function useLogin() {
  const { setTokens } = useAuthStore();
  const router = useRouter();

  return useMutation({
    mutationFn: async (payload: LoginPayload): Promise<TokenResponse> => {
      const { data } = await apiClient.post<TokenResponse>("/auth/login", payload);
      return data;
    },
    onSuccess: (data) => {
      setTokens(data.access_token, data.refresh_token);
      router.push("/dashboard");
    },
  });
}

// ── Queries ──────────────────────────────────────────────────────────────────

export function useCurrentUser() {
  const { isAuthenticated, setUser } = useAuthStore();

  return useQuery({
    queryKey: ["me"],
    queryFn: async (): Promise<UserResponse> => {
      const { data } = await apiClient.get<UserResponse>("/auth/me");
      setUser(data);
      return data;
    },
    enabled: isAuthenticated(),
    staleTime: 1000 * 60 * 5, // 5 minutes
    retry: false,
  });
}
