import { z } from "zod";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * Схема прямого списания порча/брак (WriteoffCreate контракта, admin, §4.4).
 * Склад + тип расхода (только requires_employee=false) + строки товар/кол-во/
 * причина. employee_id НЕ входит: при порче/браке он обязан быть NULL (INV-4),
 * сервер это гарантирует. number/requires_employee/author_id ставит сервер.
 *
 * Фабрика (вне спека15): кастомные сообщения переводимые → схему нужно строить
 * заново при смене языка (useMemo в странице), а не один раз при импорте модуля.
 */
export function createWriteoffSchema(t: (key: TranslationKey) => string) {
  const writeoffItemSchema = z.object({
    product_id: z
      .number({ invalid_type_error: t("writeoffForm.err.selectProduct") })
      .int()
      .positive(t("writeoffForm.err.selectProduct")),
    qty: z.coerce
      .number({ invalid_type_error: t("writeoffForm.err.enterQty") })
      .positive(t("writeoffForm.err.qtyPositive")),
    reason: z.string().max(500, t("writeoffForm.err.reasonMax")).optional(),
  });

  return z.object({
    date: z.string().min(1, t("writeoffForm.err.enterDate")),
    warehouse_id: z
      .number({ invalid_type_error: t("writeoffForm.err.selectWarehouse") })
      .int()
      .positive(t("writeoffForm.err.selectWarehouse")),
    expense_type_id: z
      .number({ invalid_type_error: t("writeoffForm.err.selectExpenseType") })
      .int()
      .positive(t("writeoffForm.err.selectExpenseType")),
    items: z.array(writeoffItemSchema).min(1, t("writeoffForm.err.addItem")),
  });
}

export type WriteoffFormValues = z.infer<ReturnType<typeof createWriteoffSchema>>;
