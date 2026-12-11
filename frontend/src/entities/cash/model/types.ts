import type { components } from "@/shared/api/schema";
import type { TranslationKey } from "@/shared/i18n/translations";

/** М5 Кассы. Типы — из schema.d.ts (§2). */
export type CashDesk = components["schemas"]["CashDeskRead"];
export type CashDeskType = components["schemas"]["CashDeskType"];
export type MoneyIncomeCreate = components["schemas"]["MoneyIncomeCreate"];
export type MoneyIncomeRead = components["schemas"]["MoneyIncomeRead"];
export type MoneyExpenseListItem = components["schemas"]["MoneyExpenseList"];
export type MoneyExpenseRead = components["schemas"]["MoneyExpenseRead"];
export type ExpenseSubmitResult = components["schemas"]["ExpenseSubmitResult"];
export type ExpenseRegistryRow = components["schemas"]["ExpenseRegistryRow"];

/** Ключи перевода подписи типа кассы — касса единая (миграция 0011). */
const CASH_DESK_LABEL_KEY: Record<CashDeskType, TranslationKey> = {
  main: "cashDesk.main",
};

/** Подпись типа кассы переводом текущего языка — вызывать с `t` из useT(). */
export function cashDeskLabel(type: CashDeskType, t: (key: TranslationKey) => string): string {
  return t(CASH_DESK_LABEL_KEY[type]);
}
