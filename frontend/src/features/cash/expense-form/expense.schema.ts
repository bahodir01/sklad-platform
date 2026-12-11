import { z } from "zod";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * Схема расхода денег (teacher/worker, §5.4). Отправляется multipart с ФАЙЛОМ
 * чека. Касса (cash_desk_id) и сотрудник (employee_id) в форме ОТСУТСТВУЮТ —
 * сервер определяет их из категории/JWT (SV-6). Чек обязателен (INV-7).
 *
 * Фабрика (вне спека15) — та же причина, что и у createRequestSchema
 * (request.schema.ts): кастомные сообщения не покрыты глобальной Zod error
 * map, поэтому схему нужно перестраивать при смене языка.
 */
export function createExpenseSchema(t: (key: TranslationKey) => string) {
  return z.object({
    expense_category_id: z
      .number({ invalid_type_error: t("expenseForm.err.selectCategory") })
      .int()
      .positive(t("expenseForm.err.selectCategory")),
    amount: z
      .coerce.number({ invalid_type_error: t("expenseForm.err.enterAmount") })
      .positive(t("expenseForm.err.amountPositive")),
    description: z.string().trim().min(1, t("expenseForm.err.describe")),
    date: z.string().min(1, t("expenseForm.err.enterDate")),
    receipt: z.instanceof(File, { message: t("expenseForm.err.attachReceipt") }),
  });
}

export type ExpenseFormValues = z.infer<ReturnType<typeof createExpenseSchema>>;
