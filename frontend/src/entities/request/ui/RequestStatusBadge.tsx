import { Badge } from "@/shared/ui/badge";
import { useT } from "@/shared/i18n/I18nContext";
import type { TranslationKey } from "@/shared/i18n/translations";
import type { RequestStatus } from "../model/types";

/**
 * Статус заявки цветным бейджем (ADR-2: статус принадлежит заявке). Цвет —
 * никогда не единственный сигнал (§11): рядом всегда текст. Статусная модель
 * фичи 13 (спека §2): draft → to_issue → issued → signed → submitted.
 */
const VARIANT: Record<RequestStatus, "muted" | "warning" | "info" | "success" | "secondary"> = {
  draft: "muted",
  to_issue: "warning",
  issued: "info",
  signed: "success",
  submitted: "secondary",
};

const LABEL_KEY: Record<RequestStatus, TranslationKey> = {
  draft: "requestStatus.draft",
  to_issue: "requestStatus.to_issue",
  issued: "requestStatus.issued",
  signed: "requestStatus.signed",
  submitted: "requestStatus.submitted",
};

export function RequestStatusBadge({ status }: { status: RequestStatus }) {
  const { t } = useT();
  return <Badge variant={VARIANT[status]}>{t(LABEL_KEY[status])}</Badge>;
}
