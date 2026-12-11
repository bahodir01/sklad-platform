import { useQuery } from "@tanstack/react-query";
import { api } from "@/shared/api/client";
import { supportMessageKeys } from "@/shared/api/query-keys";
import type { Page } from "@/shared/api/types";
import type { SupportMessage } from "../model/types";

export type SupportMessagesQueryParams = {
  page: number;
  size: number;
};

/** Журнал обращений IT-поддержки: GET /support-messages (admin, вне спека15). */
export function useSupportMessages(params: SupportMessagesQueryParams) {
  return useQuery<Page<SupportMessage>>({
    queryKey: supportMessageKeys.list(params),
    queryFn: () => api.get<Page<SupportMessage>>("/support-messages", params),
    placeholderData: (prev) => prev,
  });
}
