import { z } from "zod";

/**
 * Узбекская (лотин) локализация сообщений Zod по умолчанию — зеркалит
 * shared/lib/zod-ru.ts. Клиентская валидация — подсказка; истину по
 * правилам всё равно обеспечивает бэкенд (§10).
 */
const uzErrorMap: z.ZodErrorMap = (issue, ctx) => {
  switch (issue.code) {
    case z.ZodIssueCode.too_small:
      if (issue.type === "string") {
        return {
          message:
            issue.minimum === 1 ? "Majburiy maydon" : `Kamida ${issue.minimum} ta belgi`,
        };
      }
      return { message: "Qiymat juda kichik" };
    case z.ZodIssueCode.too_big:
      if (issue.type === "string") {
        return { message: `Ko'pi bilan ${issue.maximum} ta belgi` };
      }
      return { message: "Qiymat juda katta" };
    case z.ZodIssueCode.invalid_type:
      if (issue.received === "undefined" || issue.received === "null") {
        return { message: "Majburiy maydon" };
      }
      return { message: "Noto'g'ri qiymat" };
    case z.ZodIssueCode.invalid_enum_value:
      return { message: "Ro'yxatdan qiymat tanlang" };
    default:
      return { message: ctx.defaultError };
  }
};

export function installZodUz(): void {
  z.setErrorMap(uzErrorMap);
}
