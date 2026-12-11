import { Badge } from "./badge";
import type { CatalogStatus } from "@/shared/api/model-types";
import { useT } from "@/shared/i18n/I18nContext";

/**
 * Статус active|archived текстом + цветом (§11: цвет никогда не единственный
 * сигнал — разница читается в ч/б). Один компонент на все справочники со
 * status, чтобы бейдж не расходился между экранами.
 */
export function CatalogStatusBadge({ status }: { status: CatalogStatus }) {
  const { t } = useT();
  // Токены status.catalog: active=success, archived=muted.
  return (
    <Badge variant={status === "active" ? "success" : "muted"}>
      {status === "active" ? t("catalogStatusBadge.active") : t("catalogStatusBadge.archived")}
    </Badge>
  );
}

/** Аналог для units, у которых архивация выражена boolean is_active (К-D). */
export function ActiveBadge({ isActive }: { isActive: boolean }) {
  const { t } = useT();
  return (
    <Badge variant={isActive ? "success" : "muted"}>
      {isActive ? t("catalogStatusBadge.activeFem") : t("catalogStatusBadge.archived")}
    </Badge>
  );
}
