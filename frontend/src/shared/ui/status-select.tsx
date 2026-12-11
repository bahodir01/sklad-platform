import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./select";
import type { CatalogStatus } from "@/shared/api/model-types";
import type { FieldAria } from "./form-field";
import { useT } from "@/shared/i18n/I18nContext";

interface StatusSelectProps {
  value: CatalogStatus;
  onChange: (value: CatalogStatus) => void;
  aria: FieldAria;
}

/** Селект статуса active|archived для форм правки (§8). */
export function StatusSelect({ value, onChange, aria }: StatusSelectProps) {
  const { t } = useT();
  return (
    <Select value={value} onValueChange={(v) => onChange(v as CatalogStatus)}>
      <SelectTrigger
        id={aria.id}
        aria-invalid={aria["aria-invalid"]}
        aria-describedby={aria["aria-describedby"]}
      >
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value="active">{t("catalogStatusBadge.active")}</SelectItem>
        <SelectItem value="archived">{t("catalogStatusBadge.archived")}</SelectItem>
      </SelectContent>
    </Select>
  );
}
