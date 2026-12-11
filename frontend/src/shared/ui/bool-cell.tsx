import { useT } from "@/shared/i18n/I18nContext";

/** Булева колонка — «Да»/«Нет» текстом (§11). */
export function BoolCell({ value }: { value: boolean }) {
  const { t } = useT();
  return <span>{value ? t("common.yes") : t("common.no")}</span>;
}
