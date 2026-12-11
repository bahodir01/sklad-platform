import { useMutation, useQueryClient } from "@tanstack/react-query";
import { authKeys } from "@/shared/api/query-keys";
import type { Language } from "@/shared/api/model-types";
import type { UserRead } from "./auth-api";
import { updateMyLanguage } from "./auth-api";

/** Вне спека15: сотрудник меняет СЕБЕ язык интерфейса — PATCH /auth/me. */
export function useUpdateMyLanguage() {
  const qc = useQueryClient();
  return useMutation<UserRead, unknown, Language>({
    mutationFn: (language) => updateMyLanguage({ language }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: authKeys.me });
    },
  });
}
