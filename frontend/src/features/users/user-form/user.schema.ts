import { z } from "zod";
import type { components } from "@/shared/api/schema";
import type { TranslationKey } from "@/shared/i18n/translations";

type UserCreate = components["schemas"]["UserCreate"];
type UserUpdate = components["schemas"]["UserUpdate"];

const ROLE_VALUES = ["admin", "teacher", "worker"] as const;
const CATEGORY_VALUES = ["teacher", "worker"] as const;
const LANGUAGE_VALUES = ["ru", "uz"] as const;

/**
 * Фабрики схем (вне спека15, как в request.schema.ts/expense.schema.ts):
 * все кастомные сообщения ниже переводимые → схему нужно строить заново при
 * смене языка (useMemo в UserCreateDialog/UserEditDialog), а не один раз при
 * импорте модуля.
 */
function makeCheckInv9(t: (key: TranslationKey) => string) {
  /**
   * INV-9 на клиенте (backend/app/modules/auth/schemas.py:_validate_inv9,
   * CHECK ck_users_category_iff_admin): category IS NULL ⟺ role = 'admin'.
   * Подсказка до отправки; итина всё равно проверяет сервер (§10 apply-api-error).
   */
  return function checkInv9(
    v: { role: (typeof ROLE_VALUES)[number]; category?: (typeof CATEGORY_VALUES)[number] },
    ctx: z.RefinementCtx,
  ): void {
    if (v.role === "admin" && v.category) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["category"],
        message: t("userForm.err.categoryNotForAdmin"),
      });
    }
    if (v.role !== "admin" && !v.category) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ["category"],
        message: t("userForm.err.categoryRequired"),
      });
    }
  };
}

// email — формат проверяем всегда (если непусто); домен @npuu.uz настраивается
// на сервере (settings.email_domain) — жёсткую проверку домена на клиенте не
// дублируем, чтобы не разойтись при смене конфигурации; подсказка — в описании
// поля формы (UserFormFields), 422 email_wrong_domain — тостом с сервера.
function makeEmailField(t: (key: TranslationKey) => string) {
  return z
    .string()
    .max(255, t("userForm.err.emailMax"))
    .refine((v) => v.trim().length === 0 || z.string().email().safeParse(v.trim()).success, {
      message: t("userForm.err.emailInvalid"),
    });
}

// phone — гибкий человеческий ввод (пробелы/скобки/дефисы/00-префикс), как
// и у email домен на клиенте не дублируем: финальную нормализацию и формат
// (^\+\d{9,15}$) проверяет сервер (app/shared/phone.py), 422 phone_invalid
// придёт текстом с бэка (§10 apply-api-error). На клиенте — только «раз
// заполнено, там должны быть цифры», чтобы не гонять пустую мешанину букв.
function makePhoneField(t: (key: TranslationKey) => string) {
  return z
    .string()
    .max(32, t("userForm.err.phoneMax"))
    .refine((v) => v.trim().length === 0 || /\d/.test(v), {
      message: t("userForm.err.phoneDigits"),
    });
}

export function createUserCreateSchema(t: (key: TranslationKey) => string) {
  return z
    .object({
      full_name: z.string().trim().min(1, t("userForm.err.fullNameRequired")).max(255),
      username: z
        .string()
        .trim()
        .min(1, t("userForm.err.usernameRequired"))
        .max(150)
        .regex(/^\S+$/, t("userForm.err.usernameNoSpaces")),
      email: makeEmailField(t),
      phone: makePhoneField(t),
      role: z.enum(ROLE_VALUES),
      category: z.enum(CATEGORY_VALUES).optional(),
      can_submit_expenses: z.boolean(),
      language: z.enum(LANGUAGE_VALUES),
      password: z.string().min(8, t("userForm.err.passwordMin")).max(128),
    })
    .superRefine(makeCheckInv9(t));
}

export type UserCreateFormValues = z.infer<ReturnType<typeof createUserCreateSchema>>;

export function createUserUpdateSchema(t: (key: TranslationKey) => string) {
  return z
    .object({
      full_name: z.string().trim().min(1, t("userForm.err.fullNameRequired")).max(255),
      email: makeEmailField(t),
      phone: makePhoneField(t),
      role: z.enum(ROLE_VALUES),
      category: z.enum(CATEGORY_VALUES).optional(),
      is_active: z.boolean(),
      can_submit_expenses: z.boolean(),
      language: z.enum(LANGUAGE_VALUES),
    })
    .superRefine(makeCheckInv9(t));
}

export type UserUpdateFormValues = z.infer<ReturnType<typeof createUserUpdateSchema>>;

function normEmail(v: string): string | null {
  const t = v.trim();
  return t.length > 0 ? t : null;
}

function normPhone(v: string): string | null {
  const t = v.trim();
  return t.length > 0 ? t : null;
}

/** Тело создания — ровно create-поля (§14): full_name, username, email, phone,
 * role, category, password. category обнуляется для admin на клиенте до
 * отправки — зеркалит INV-9, финальную проверку всё равно делает схема/CHECK
 * на сервере. */
export function toUserCreate(v: UserCreateFormValues): UserCreate {
  return {
    full_name: v.full_name,
    username: v.username,
    email: normEmail(v.email),
    phone: normPhone(v.phone),
    role: v.role,
    category: v.role === "admin" ? null : (v.category ?? null),
    can_submit_expenses: v.can_submit_expenses,
    language: v.language,
    password: v.password,
  };
}

/** Тело правки — update-поля: full_name, email, phone, role, category,
 * is_active. username не входит (api.update=false — логин не меняется, §14). */
export function toUserUpdate(v: UserUpdateFormValues): UserUpdate {
  return {
    full_name: v.full_name,
    email: normEmail(v.email),
    phone: normPhone(v.phone),
    role: v.role,
    category: v.role === "admin" ? null : (v.category ?? null),
    is_active: v.is_active,
    can_submit_expenses: v.can_submit_expenses,
    language: v.language,
  };
}
