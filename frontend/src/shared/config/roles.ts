import type { Language, UserRole } from "../api/model-types";

/** Роли RBAC (ТЗ §1, backend shared/enums.py:UserRole). */
export const ROLES: Record<UserRole, string> = {
  admin: "Администратор",
  teacher: "Учитель",
  worker: "Работник",
};

// Вне спека15: узбекская метка — только там, где роль видит сам сотрудник
// (шапка сайта, AppHeader). Админские экраны (Пользователи) роль не
// переключают — там `lang` не передают, дефолт 'ru' сохраняет поведение.
const ROLES_UZ: Record<UserRole, string> = {
  admin: "Administrator",
  teacher: "O'qituvchi",
  worker: "Ishchi",
};

export function roleLabel(role: UserRole, lang: Language = "ru"): string {
  const dict = lang === "uz" ? ROLES_UZ : ROLES;
  return dict[role] ?? role;
}

/** Права уровня приложения. can() — единственный источник «можно писать». */
export type Permission = "catalog:write";
