import { useMemo, useState } from "react";
import { KeyRound } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { useResetPassword } from "@/entities/user/api/mutations";
import type { User } from "@/entities/user/model/types";
import { Button } from "@/shared/ui/button";
import { PasswordInput } from "@/shared/ui/password-input";
import { FormField } from "@/shared/ui/form-field";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/shared/ui/dialog";
import { applyApiError } from "@/shared/lib/apply-api-error";
import { useT } from "@/shared/i18n/I18nContext";
import { createResetPasswordSchema, type ResetPasswordFormValues } from "./reset-password.schema";

const EMPTY: ResetPasswordFormValues = { password: "", confirm: "" };

/**
 * Сброс пароля (§14 backend): POST /users/{id}/reset-password → 204. Гасит все
 * refresh-сессии пользователя в Redis (сервер) — отдельная операция от PATCH,
 * поэтому отдельный диалог. Подтверждение пароля — клиентская проверка (не
 * контрактное поле, в теле запроса не участвует).
 */
export function ResetPasswordDialog({ row }: { row: User }) {
  const { t } = useT();
  const [open, setOpen] = useState(false);
  const mutation = useResetPassword();
  const resetPasswordSchema = useMemo(() => createResetPasswordSchema(t), [t]);
  const form = useForm<ResetPasswordFormValues>({
    resolver: zodResolver(resetPasswordSchema),
    defaultValues: EMPTY,
  });
  const {
    register,
    formState: { errors },
  } = form;

  const onSubmit = (values: ResetPasswordFormValues) => {
    mutation.mutate(
      { id: row.id, password: values.password },
      {
        onSuccess: () => {
          toast.success(t("resetPassword.done", { username: row.username }));
          form.reset(EMPTY);
          setOpen(false);
        },
        onError: (error) => applyApiError(error, form.setError),
      },
    );
  };

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (!next) form.reset(EMPTY);
      }}
    >
      <DialogTrigger asChild>
        <Button variant="ghost" size="sm" aria-label={t("resetPassword.triggerAria", { username: row.username })}>
          <KeyRound />
          {t("resetPassword.trigger")}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("resetPassword.title", { username: row.username })}</DialogTitle>
          <DialogDescription>
            {t("resetPassword.desc", { fullName: row.full_name })}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <FormField id="password" label={t("resetPassword.newPassword")} required error={errors.password?.message}>
            {(aria) => (
              <PasswordInput {...aria} {...register("password")} autoComplete="new-password" autoFocus />
            )}
          </FormField>

          <FormField id="confirm" label={t("resetPassword.confirmPassword")} required error={errors.confirm?.message}>
            {(aria) => (
              <PasswordInput {...aria} {...register("confirm")} autoComplete="new-password" />
            )}
          </FormField>

          <DialogFooter>
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? t("common.saving") : t("resetPassword.submit")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
