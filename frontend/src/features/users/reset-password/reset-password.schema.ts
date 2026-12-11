import { z } from "zod";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * Тело POST /users/{id}/reset-password (§14 backend: PasswordResetIn, min 8).
 * Фабрика (вне спека15): кастомные сообщения переводимые → схему нужно строить
 * заново при смене языка (useMemo в диалоге), а не один раз при импорте модуля.
 */
export function createResetPasswordSchema(t: (key: TranslationKey) => string) {
  return z
    .object({
      password: z.string().min(8, t("resetPassword.err.min8")).max(128),
      confirm: z.string().min(1, t("resetPassword.err.required")),
    })
    .refine((v) => v.password === v.confirm, {
      message: t("resetPassword.err.mismatch"),
      path: ["confirm"],
    });
}

export type ResetPasswordFormValues = z.infer<ReturnType<typeof createResetPasswordSchema>>;
