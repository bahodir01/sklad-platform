import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/shared/api/client";
import type { components } from "@/shared/api/schema";
import { printSettingsKeys } from "@/shared/api/query-keys";

export type PrintSettings = components["schemas"]["PrintSettingsRead"];
export type PrintSettingsUpdate = components["schemas"]["PrintSettingsUpdate"];

/** Реквизиты бланков: GET /admin/print-settings (admin). */
export function usePrintSettings() {
  return useQuery<PrintSettings>({
    queryKey: printSettingsKeys.all,
    queryFn: () => api.get<PrintSettings>("/admin/print-settings"),
  });
}

/** PUT /admin/print-settings — действует со следующей печати бланка. */
export function useUpdatePrintSettings() {
  const qc = useQueryClient();
  return useMutation<PrintSettings, unknown, PrintSettingsUpdate>({
    mutationFn: (body) => api.put<PrintSettings>("/admin/print-settings", body),
    onSuccess: (data) => {
      qc.setQueryData(printSettingsKeys.all, data);
    },
  });
}
