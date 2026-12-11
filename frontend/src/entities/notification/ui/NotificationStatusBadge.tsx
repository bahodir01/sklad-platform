import { Badge } from "@/shared/ui/badge";
import { useT } from "@/shared/i18n/I18nContext";
import type { TranslationKey } from "@/shared/i18n/translations";
import type { NotificationStatus } from "../model/types";

/**
 * Статус уведомления цветным бейджем (§4). Автозакрытие при остатке 0 (SV-7).
 *   draft → серый · in_progress → синий · closed → зелёный.
 * Цвет не единственный сигнал — рядом текст (§11).
 */
const VARIANT: Record<NotificationStatus, "muted" | "info" | "success"> = {
  draft: "muted",
  in_progress: "info",
  closed: "success",
};

const LABEL_KEY: Record<NotificationStatus, TranslationKey> = {
  draft: "notificationStatus.draft",
  in_progress: "notificationStatus.in_progress",
  closed: "notificationStatus.closed",
};

export function NotificationStatusBadge({ status }: { status: NotificationStatus }) {
  const { t } = useT();
  return <Badge variant={VARIANT[status]}>{t(LABEL_KEY[status])}</Badge>;
}
