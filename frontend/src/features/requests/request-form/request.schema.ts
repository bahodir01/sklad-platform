import { z } from "zod";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * Схема заявки (RequestCreate контракта): warehouse_id, reason, items[].
 * employee_id НЕ входит — сервер ставит из JWT (api.create=false, SV-6-аналог).
 * warehouse_id — только склад списания (AP-12), опции фильтрует форма.
 *
 * Фабрика, а не статический экспорт (вне спека15): кастомные сообщения
 * (`positive("...")` и т.п.) — не то же самое, что глобальная Zod error map
 * (shared/lib/zod-ru.ts) — та ловит только «поле пустое»/«неверный тип» и
 * НЕ покрывает `.positive()`/`.min()` с явным текстом. Раз они переводимые —
 * схему нужно строить заново при смене языка (см. `useMemo` в
 * RequestCreateDialog), а не один раз при импорте модуля.
 */
export function createRequestSchema(t: (key: TranslationKey) => string) {
  const requestItemSchema = z.object({
    product_id: z
      .number({ invalid_type_error: t("requestForm.err.selectProduct") })
      .int()
      .positive(t("requestForm.err.selectProduct")),
    qty: z
      .number({ invalid_type_error: t("requestForm.err.enterQty") })
      .positive(t("requestForm.err.qtyPositive")),
  });

  return z.object({
    warehouse_id: z
      .number({ invalid_type_error: t("requestForm.err.selectWarehouse") })
      .int()
      .positive(t("requestForm.err.selectWarehouse")),
    reason: z.string().trim().min(1, t("requestForm.err.enterReason")),
    items: z.array(requestItemSchema).min(1, t("requestForm.err.addItem")),
  });
}

export type RequestFormValues = z.infer<ReturnType<typeof createRequestSchema>>;
