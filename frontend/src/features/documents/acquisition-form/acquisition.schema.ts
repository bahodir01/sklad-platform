import { z } from "zod";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * Схема приобретения (AcquisitionCreate контракта, admin, §6.2). Проводится на
 * основании уведомления: notification_id — из контекста, строки прогружаются из
 * остатка к приобретению. number/author_id — сервер. Контроль перезакупки
 * (SV-1/§4.2) — на сервере; его 422 показываем тостером.
 *
 * Фабрика (вне спека15): кастомные сообщения переводимые → схему нужно строить
 * заново при смене языка (useMemo в диалоге), а не один раз при импорте модуля.
 */
export function createAcquisitionSchema(t: (key: TranslationKey) => string) {
  const acquisitionItemSchema = z.object({
    product_id: z.number().int().positive(),
    qty: z.coerce
      .number({ invalid_type_error: t("acquisitionForm.err.enterQty") })
      .positive(t("acquisitionForm.err.qtyPositive")),
    price: z.preprocess(
      (v) => (v === "" || v == null ? undefined : v),
      z.coerce
        .number({ invalid_type_error: t("acquisitionForm.err.priceNumber") })
        .min(0, t("acquisitionForm.err.priceNegative"))
        .optional(),
    ),
  });

  return z.object({
    date: z.string().min(1, t("acquisitionForm.err.enterDate")),
    warehouse_id: z
      .number({ invalid_type_error: t("acquisitionForm.err.selectWarehouse") })
      .int()
      .positive(t("acquisitionForm.err.selectWarehouse")),
    supplier: z.string().max(255).optional(),
    items: z.array(acquisitionItemSchema).min(1, t("acquisitionForm.err.noItems")),
  });
}

export type AcquisitionFormValues = z.infer<ReturnType<typeof createAcquisitionSchema>>;
