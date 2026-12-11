import { Badge } from "@/shared/ui/badge";
import { roleLabel } from "@/shared/config/roles";
import { useT } from "@/shared/i18n/I18nContext";
import type { components } from "@/shared/api/schema";

type UserCategory = components["schemas"]["UserCategory"];

const VARIANT: Record<UserCategory, "info" | "muted"> = {
  teacher: "info",
  worker: "muted",
};

/**
 * Категория сотрудника бейджем (§6.3/§6.4). Цвет — никогда не единственный
 * сигнал (§11): в бейдже всегда текст «Учитель»/«Работник». UserCategory —
 * подмножество UserRole (без admin), поэтому подпись берётся из общего
 * roleLabel() (shared/config/roles.ts), чтобы термины не разъезжались.
 *   teacher → info (синий) · worker → muted (серый).
 */
export function CategoryBadge({ category }: { category: UserCategory | null | undefined }) {
  const { lang } = useT();
  if (!category) return null;
  return <Badge variant={VARIANT[category]}>{roleLabel(category, lang)}</Badge>;
}

interface EmployeeCellProps {
  employeeId: number;
  /** Вычисляемое поле бэка (JOIN на users). Может быть null для старых записей. */
  fullName?: string | null;
  category?: UserCategory | null;
}

/**
 * Сотрудник в очереди «К печати» и реестре (§6.3/§6.4): реальное ФИО + бейдж
 * категории. Раньше рисовалось «Сотрудник #id» — теперь бэк отдаёт
 * employee_full_name / employee_category (JOIN на users, тот же приём, что в ДДС).
 * Если ФИО не пришло (например, историческая запись) — честный фолбэк на #id.
 */
export function EmployeeCell({ employeeId, fullName, category }: EmployeeCellProps) {
  const { t } = useT();
  return (
    <div className="flex items-center gap-2">
      <span className="font-medium">{fullName?.trim() || t("employeeCell.fallback", { id: employeeId })}</span>
      <CategoryBadge category={category} />
    </div>
  );
}
