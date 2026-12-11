import { z } from "zod";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * Тело PUT /admin/integrations/{kind} (спека15 §5а): `secret` — сырой текст
 * (bot-токен / API-ключ), контракт не задаёт длину для `secret_encrypted`
 * (`text NULL`, шифротекст) — реальная проверка формата/валидности идёт на
 * сервере (Telegram `getMe` / формат `sk-ant-...`). На клиенте — только
 * «поле не пустое», чтобы не гонять заведомо пустой ввод на сервер.
 *
 * Фабрика (вне спека15): кастомное сообщение переводимое → схему нужно строить
 * заново при смене языка (useMemo в IntegrationCard), а не один раз при импорте.
 */
export function createIntegrationSecretSchema(t: (key: TranslationKey) => string) {
  return z.object({
    secret: z.string().min(1, t("integrationCard.err.enterSecret")),
  });
}

export type IntegrationSecretFormValues = z.infer<ReturnType<typeof createIntegrationSecretSchema>>;
