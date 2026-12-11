import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/shared/api/client";
import type { DiscoveredChat, NotifierBot, NotifierCategory, NotifierGroup } from "../model/types";

const BASE = "/admin/group-notifier";

export const groupNotifierKeys = {
  all: ["group-notifier"] as const,
  bots: ["group-notifier", "bots"] as const,
  groups: ["group-notifier", "groups"] as const,
};

export function useNotifierBots() {
  return useQuery<NotifierBot[]>({
    queryKey: groupNotifierKeys.bots,
    queryFn: () => api.get<NotifierBot[]>(`${BASE}/bots`),
    retry: false,
    // Статус пересылки меняется в фоне (бот запустился / токен отозван).
    refetchInterval: 15_000,
  });
}

export function useNotifierGroups() {
  return useQuery<NotifierGroup[]>({
    queryKey: groupNotifierKeys.groups,
    queryFn: () => api.get<NotifierGroup[]>(`${BASE}/groups`),
    retry: false,
  });
}

function useInvalidateAll() {
  const qc = useQueryClient();
  return () => qc.invalidateQueries({ queryKey: groupNotifierKeys.all });
}

/** Токен проверяется сервисом через Telegram getMe до сохранения. */
export function useAddNotifierBot() {
  const invalidate = useInvalidateAll();
  return useMutation<NotifierBot, unknown, { token: string; name: string | null }>({
    mutationFn: (body) => api.post<NotifierBot>(`${BASE}/bots`, body),
    onSuccess: invalidate,
  });
}

/** Название и список разрешённых отправителей (пусто — любой). */
export function useUpdateNotifierBot() {
  const invalidate = useInvalidateAll();
  return useMutation<
    NotifierBot,
    unknown,
    { id: string; name?: string; allowed_user_ids?: number[] }
  >({
    mutationFn: ({ id, ...body }) => api.patch<NotifierBot>(`${BASE}/bots/${id}`, body),
    onSuccess: invalidate,
  });
}

export function useAddNotifierCategory() {
  const invalidate = useInvalidateAll();
  return useMutation<NotifierCategory, unknown, { botId: string; name: string }>({
    mutationFn: ({ botId, name }) =>
      api.post<NotifierCategory>(`${BASE}/bots/${botId}/categories`, { name }),
    onSuccess: invalidate,
  });
}

export function useDeleteNotifierCategory() {
  const invalidate = useInvalidateAll();
  return useMutation<void, unknown, { botId: string; categoryId: string }>({
    mutationFn: ({ botId, categoryId }) => api.del(`${BASE}/bots/${botId}/categories/${categoryId}`),
    onSuccess: invalidate,
  });
}

/** Удаляет бота и каскадом все его группы. */
export function useDeleteNotifierBot() {
  const invalidate = useInvalidateAll();
  return useMutation<void, unknown, string>({
    mutationFn: (id) => api.del(`${BASE}/bots/${id}`),
    onSuccess: invalidate,
  });
}

export function useDiscoverChats() {
  return useMutation<DiscoveredChat[], unknown, string>({
    mutationFn: (botId) => api.get<DiscoveredChat[]>(`${BASE}/bots/${botId}/discover`),
  });
}

export function useAddNotifierGroup() {
  const invalidate = useInvalidateAll();
  return useMutation<
    NotifierGroup,
    unknown,
    { bot_id: string; chat_id: number | string; title: string | null }
  >({
    mutationFn: (body) => api.post<NotifierGroup>(`${BASE}/groups`, body),
    onSuccess: invalidate,
  });
}

export function useDeleteNotifierGroup() {
  const invalidate = useInvalidateAll();
  return useMutation<void, unknown, string>({
    mutationFn: (id) => api.del(`${BASE}/groups/${id}`),
    onSuccess: invalidate,
  });
}
