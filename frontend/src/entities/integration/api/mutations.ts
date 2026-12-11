import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/shared/api/client";
import { integrationKeys } from "@/shared/api/query-keys";
import type { Integration, IntegrationKind } from "../model/types";

/**
 * Сохранить и проверить секрет: PUT /admin/integrations/{kind} (admin,
 * спека15 §5а). Сервер проверяет секрет ДО сохранения (Telegram `getMe` /
 * формат ai_search-ключа) — невалидный секрет вернёт 422 с готовым текстом
 * ошибки (в т.ч. дословно от Telegram) и НЕ сохранится.
 */
export function useUpdateIntegration() {
  const qc = useQueryClient();
  return useMutation<Integration, unknown, { kind: IntegrationKind; secret: string }>({
    mutationFn: ({ kind, secret }) =>
      api.put<Integration>(`/admin/integrations/${kind}`, { secret }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: integrationKeys.all });
    },
  });
}

/** Отключить интеграцию: POST /admin/integrations/{kind}/disable (admin). */
export function useDisableIntegration() {
  const qc = useQueryClient();
  return useMutation<Integration, unknown, { kind: IntegrationKind }>({
    mutationFn: ({ kind }) => api.post<Integration>(`/admin/integrations/${kind}/disable`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: integrationKeys.all });
    },
  });
}

/**
 * Кнопка «Kampus service» в меню бота: ссылка на отдельный бот.
 * PUT /admin/integrations/telegram/kampus-service (admin). Сервер принимает
 * @username / username / https://t.me/…, хранит ссылку; null — убрать кнопку.
 */
export function useUpdateTelegramKampusService() {
  const qc = useQueryClient();
  return useMutation<Integration, unknown, { link: string | null }>({
    mutationFn: ({ link }) =>
      api.put<Integration>("/admin/integrations/telegram/kampus-service", { link }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: integrationKeys.all });
    },
  });
}

/**
 * IT-поддержка бота (вне спека15): chat_id служебной группы для форвардинга
 * обращений. PUT /admin/integrations/telegram/support-group (admin) — не
 * секрет, сохраняется как есть, без проверки токеном.
 */
export function useUpdateTelegramSupportGroup() {
  const qc = useQueryClient();
  return useMutation<Integration, unknown, { chatId: number | null }>({
    mutationFn: ({ chatId }) =>
      api.put<Integration>("/admin/integrations/telegram/support-group", { chat_id: chatId }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: integrationKeys.all });
    },
  });
}
