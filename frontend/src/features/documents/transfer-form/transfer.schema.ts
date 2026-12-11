import { z } from "zod";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * Схема перемещения (TransferCreate контракта, admin, §6.3). Источник → получатель
 * + строки. number/author_id — сервер; проводка делает две записи ledger (SV-3).
 * Склад-получатель обязан отличаться от источника (иначе перемещение бессмысленно
 * и его отверг бы сервер).
 *
 * Фабрика (вне спека15): кастомные сообщения переводимые → схему нужно строить
 * заново при смене языка (useMemo в странице), а не один раз при импорте модуля.
 */
export function createTransferSchema(t: (key: TranslationKey) => string) {
  const transferItemSchema = z.object({
    product_id: z
      .number({ invalid_type_error: t("transferForm.err.selectProduct") })
      .int()
      .positive(t("transferForm.err.selectProduct")),
    qty: z.coerce
      .number({ invalid_type_error: t("transferForm.err.enterQty") })
      .positive(t("transferForm.err.qtyPositive")),
  });

  return z
    .object({
      date: z.string().min(1, t("transferForm.err.enterDate")),
      from_warehouse_id: z
        .number({ invalid_type_error: t("transferForm.err.selectWarehouse") })
        .int()
        .positive(t("transferForm.err.selectFromWarehouse")),
      to_warehouse_id: z
        .number({ invalid_type_error: t("transferForm.err.selectWarehouse") })
        .int()
        .positive(t("transferForm.err.selectToWarehouse")),
      items: z.array(transferItemSchema).min(1, t("transferForm.err.addItem")),
    })
    .refine((v) => v.from_warehouse_id !== v.to_warehouse_id, {
      message: t("transferForm.err.differentWarehouse"),
      path: ["to_warehouse_id"],
    });
}

export type TransferFormValues = z.infer<ReturnType<typeof createTransferSchema>>;
