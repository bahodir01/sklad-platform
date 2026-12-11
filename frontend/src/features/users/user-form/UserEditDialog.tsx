import { useMemo, useState } from "react";
import { Pencil } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { useUpdateUser } from "@/entities/user/api/mutations";
import { useMe } from "@/entities/session/api/use-me";
import type { User } from "@/entities/user/model/types";
import { fieldByName } from "@/shared/lib/field-descriptor";
import { userFields } from "@/entities/user/model/fields";
import { Button } from "@/shared/ui/button";
import { Input } from "@/shared/ui/input";
import { Checkbox } from "@/shared/ui/checkbox";
import { FormField } from "@/shared/ui/form-field";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/shared/ui/select";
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
import { RoleCategoryFields } from "./RoleCategoryFields";
import { toUserUpdate, createUserUpdateSchema, type UserUpdateFormValues } from "./user.schema";

function toFormValues(row: User): UserUpdateFormValues {
  return {
    full_name: row.full_name,
    email: row.email ?? "",
    phone: row.phone ?? "",
    role: row.role,
    category: row.category ?? undefined,
    is_active: row.is_active,
    can_submit_expenses: row.can_submit_expenses,
    language: row.language,
  };
}

/**
 * Правка пользователя (§14): PATCH /users/{id} — full_name/email/role/category/
 * is_active. username не входит (api.update=false) — показан readonly. UserList
 * уже несёт все поля, нужные форме (в отличие от warehouses, где address
 * get_index=false) — префилл из строки таблицы, без догрузки GET /users/{id}.
 *
 * Самозащита админа (зеркало серверной self_deactivation_forbidden, §14): если
 * редактируем СЕБЯ (id === useMe().id) — чекбокс "Активен" задизейблен, снять
 * его нельзя. Самоуничижение роли (self_demotion_forbidden) на клиенте не
 * блокируем — по ТЗ блокируется только is_active; попытка сменить свою роль
 * вернёт 422 с сервера, текст — тостом (apply-api-error).
 */
export function UserEditDialog({ row }: { row: User }) {
  const { t } = useT();
  const L = (name: string) => {
    const f = fieldByName(userFields, name);
    return f.labelKey ? t(f.labelKey) : f.label;
  };
  const [open, setOpen] = useState(false);
  const { data: me } = useMe();
  const isSelf = me != null && me.id === row.id;
  const mutation = useUpdateUser();
  const userUpdateSchema = useMemo(() => createUserUpdateSchema(t), [t]);

  const form = useForm<UserUpdateFormValues>({
    resolver: zodResolver(userUpdateSchema),
    defaultValues: toFormValues(row),
  });
  const {
    register,
    control,
    watch,
    setValue,
    formState: { errors },
  } = form;
  const category = watch("category");
  const role = watch("role");

  const onSubmit = (values: UserUpdateFormValues) => {
    // Самозащита на клиенте зеркалит сервер: свою активность не трогаем, даже
    // если чекбокс каким-то образом получил бы иное значение.
    const safeValues = isSelf ? { ...values, is_active: true } : values;
    mutation.mutate(
      { id: row.id, body: toUserUpdate(safeValues) },
      {
        onSuccess: () => {
          toast.success(t("common.changesSaved"));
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
        if (next) form.reset(toFormValues(row));
      }}
    >
      <DialogTrigger asChild>
        <Button variant="ghost" size="sm" aria-label={t("userForm.editAria", { name: row.full_name })}>
          <Pencil />
          {t("common.edit")}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("userForm.editTitle", { name: row.full_name })}</DialogTitle>
          <DialogDescription>{t("userForm.editDesc")}</DialogDescription>
        </DialogHeader>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <FormField id="username-ro" label={L("username")}>
            {(aria) => <Input {...aria} value={row.username} disabled readOnly />}
          </FormField>

          <FormField id="full_name" label={L("full_name")} required error={errors.full_name?.message}>
            {(aria) => <Input {...aria} {...register("full_name")} maxLength={255} autoFocus />}
          </FormField>

          <FormField
            id="email"
            label={L("email")}
            error={errors.email?.message}
            description={t("userForm.emailDesc")}
          >
            {(aria) => <Input {...aria} {...register("email")} type="email" maxLength={255} />}
          </FormField>

          <FormField
            id="phone"
            label={L("phone")}
            error={errors.phone?.message}
            description={t("userForm.phoneDesc")}
          >
            {(aria) => (
              <Input {...aria} {...register("phone")} type="tel" maxLength={32} placeholder="+998 90 123 45 67" />
            )}
          </FormField>

          <Controller
            control={control}
            name="role"
            render={({ field }) => (
              <RoleCategoryFields
                role={field.value}
                category={category}
                onRoleChange={(v) => {
                  field.onChange(v);
                  if (v === "admin") setValue("category", undefined);
                }}
                onCategoryChange={(v) => setValue("category", v)}
                roleError={errors.role?.message}
                categoryError={errors.category?.message}
              />
            )}
          />

          {role !== "admin" ? (
            <Controller
              control={control}
              name="can_submit_expenses"
              render={({ field }) => (
                <FormField
                  id="can_submit_expenses"
                  label={L("can_submit_expenses")}
                  inline
                  description={t("userForm.canSubmitExpensesDesc")}
                >
                  {(aria) => (
                    <Checkbox
                      id={aria.id}
                      aria-describedby={aria["aria-describedby"]}
                      checked={field.value}
                      onCheckedChange={(v) => field.onChange(v === true)}
                    />
                  )}
                </FormField>
              )}
            />
          ) : null}

          <Controller
            control={control}
            name="language"
            render={({ field }) => (
              <FormField id="language" label={L("language")} error={errors.language?.message}>
                {(aria) => (
                  <Select value={field.value} onValueChange={field.onChange}>
                    <SelectTrigger
                      id={aria.id}
                      aria-invalid={aria["aria-invalid"]}
                      aria-describedby={aria["aria-describedby"]}
                    >
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="ru">{t("users.langRu")}</SelectItem>
                      <SelectItem value="uz">{t("users.langUz")}</SelectItem>
                    </SelectContent>
                  </Select>
                )}
              </FormField>
            )}
          />

          <Controller
            control={control}
            name="is_active"
            render={({ field }) => (
              <FormField
                id="is_active"
                label={L("is_active")}
                inline
                description={
                  isSelf ? t("userForm.selfDeactivateDesc") : undefined
                }
              >
                {(aria) => (
                  <Checkbox
                    id={aria.id}
                    aria-describedby={aria["aria-describedby"]}
                    checked={field.value}
                    disabled={isSelf}
                    onCheckedChange={(v) => field.onChange(v === true)}
                  />
                )}
              </FormField>
            )}
          />

          <DialogFooter>
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? t("common.saving") : t("common.save")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
