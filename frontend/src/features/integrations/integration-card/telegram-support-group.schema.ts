import { z } from "zod";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * Тело PUT /admin/integrations/telegram/support-group (вне спека15): chat_id
 * служебной группы для IT-поддержки бота. Строка на клиенте (обычно
 * отрицательное число для группы/супергруппы, напр. -1001234567890) —
 * `Number()` в компоненте перед отправкой; пустое значение = очистить.
 *
 * Фабрика (вне спека15): кастомное сообщение переводимое → схему нужно строить
 * заново при смене языка (useMemo в IntegrationCard), а не один раз при импорте.
 */
export function createTelegramSupportGroupSchema(t: (key: TranslationKey) => string) {
  return z.object({
    // Имя поля = имя атрибута в TelegramSupportGroupUpdate (не camelCase):
    // applyApiError сопоставляет 422 errors[].loc → setError по этому имени
    // ровно как для secret/id (см. apply-api-error.ts).
    chat_id: z
      .string()
      .trim()
      .regex(/^-?\d*$/, t("integrationCard.err.chatIdFormat")),
  });
}

export type TelegramSupportGroupFormValues = z.infer<ReturnType<typeof createTelegramSupportGroupSchema>>;
