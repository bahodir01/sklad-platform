import { z } from "zod";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * Схема прихода в кассу (MoneyIncomeCreate контракта, ТОЛЬКО admin, §7.2).
 * author_id — сервер из JWT (api.create=false). Касса единая — её берёт сервер,
 * в форме выбора кассы нет.
 *
 * Фабрика (вне спека15): кастомные сообщения переводимые → схему нужно строить
 * заново при смене языка (useMemo в форме), а не один раз при импорте модуля.
 */
export function createIncomeSchema(t: (key: TranslationKey) => string) {
  return z.object({
    amount: z.coerce
      .number({ invalid_type_error: t("incomeForm.err.enterAmount") })
      .positive(t("incomeForm.err.amountPositive")),
    date: z.string().min(1, t("incomeForm.err.enterDate")),
    comment: z.string().max(500).optional(),
  });
}

export type IncomeFormValues = z.infer<ReturnType<typeof createIncomeSchema>>;
