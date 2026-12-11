import type { UserCategory, Language } from "@/shared/api/model-types";
import { roleLabel } from "@/shared/config/roles";

/**
 * category NULL ⟺ role=admin (INV-9) — «—» в таблице/деталях для админа.
 * UserCategory — подмножество UserRole (без admin), поэтому подпись берётся
 * из общего roleLabel() (shared/config/roles.ts), чтобы термины teacher/worker
 * не разъезжались между «Роль» и «Категория». lang по умолчанию 'ru', как у
 * roleLabel — старые вызовы без lang продолжают работать.
 */
export function categoryLabel(category: UserCategory | null | undefined, lang: Language = "ru"): string {
  if (!category) return "—";
  return roleLabel(category, lang);
}
