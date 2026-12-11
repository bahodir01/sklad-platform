import { z } from "zod";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * Схема уведомления (NotificationCreate контракта, admin, §6.1). Состав —
 * ровно create-поля: date, warehouse_id, division_name, body_text, comment?,
 * items[{product_id, qty_requested}]. number/author_id/status — сервер.
 *
 * Фабрика (вне спека15, как в request.schema.ts/expense.schema.ts): кастомные
 * сообщения переводимые → схему нужно строить заново при смене языка (useMemo
 * в диалогах создания/правки), а не один раз при импорте модуля.
 */
export function createNotificationSchema(t: (key: TranslationKey) => string) {
  const notificationItemSchema = z.object({
    product_id: z
      .number({ invalid_type_error: t("notificationForm.err.selectProduct") })
      .int()
      .positive(t("notificationForm.err.selectProduct")),
    qty_requested: z.coerce
      .number({ invalid_type_error: t("notificationForm.err.enterQty") })
      .positive(t("notificationForm.err.qtyPositive")),
  });

  const headerLine = z.string().trim().min(1, t("notificationForm.err.enterHeader")).max(255);

  return z.object({
    date: z.string().min(1, t("notificationForm.err.enterDate")),
    warehouse_id: z
      .number({ invalid_type_error: t("notificationForm.err.selectWarehouse") })
      .int()
      .positive(t("notificationForm.err.selectWarehouse")),
    division_name: z.string().trim().min(1, t("notificationForm.err.enterDivision")).max(255),
    body_text: z.string().trim().min(1, t("notificationForm.err.enterBodyText")),
    comment: z.string().optional(),
    // Шапка бланка «кому / от кого» — своя у каждого уведомления.
    addressee_line1: headerLine,
    addressee_line2: headerLine,
    sender_line1: headerLine,
    sender_line2: headerLine,
    items: z.array(notificationItemSchema).min(1, t("notificationForm.err.addItem")),
  });
}

export type NotificationFormValues = z.infer<ReturnType<typeof createNotificationSchema>>;
