import { useMemo, useState } from "react";
import { Plus } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { useCreateUser } from "@/entities/user/api/mutations";
import { fieldByName } from "@/shared/lib/field-descriptor";
import { userFields } from "@/entities/user/model/fields";
import { Button } from "@/shared/ui/button";
import { Checkbox } from "@/shared/ui/checkbox";
import { Input } from "@/shared/ui/input";
import { PasswordInput } from "@/shared/ui/password-input";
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
import { toUserCreate, createUserCreateSchema, type UserCreateFormValues } from "./user.schema";

const EMPTY: UserCreateFormValues = {
  full_name: "",
  username: "",
  email: "",
  phone: "",
  role: "worker",
  category: "worker",
  can_submit_expenses: true,
  language: "ru",
  password: "",
};

/**
 * Создание пользователя (§14 backend): POST /users — full_name, username,
 * email (опц.), role, category (скрыт/не отправляется для admin, INV-9),
 * password (мин. 8, показать/скрыть). is_active в create не входит
 * (api.create=false) — новый пользователь всегда активен на сервере.
 */
export function UserCreateDialog() {
  const { t } = useT();
  const L = (name: string) => {
    const f = fieldByName(userFields, name);
    return f.labelKey ? t(f.labelKey) : f.label;
  };
  const [open, setOpen] = useState(false);
  const mutation = useCreateUser();
  const userCreateSchema = useMemo(() => createUserCreateSchema(t), [t]);
  const form = useForm<UserCreateFormValues>({
    resolver: zodResolver(userCreateSchema),
    defaultValues: EMPTY,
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

  const onSubmit = (values: UserCreateFormValues) => {
    mutation.mutate(toUserCreate(values), {
      onSuccess: () => {
        toast.success(t("userForm.created"));
        form.reset(EMPTY);
        setOpen(false);
      },
      onError: (error) => applyApiError(error, form.setError),
    });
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
        <Button>
          <Plus />
          {t("userForm.addBtn")}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("userForm.createTitle")}</DialogTitle>
          <DialogDescription>{t("userForm.createDesc")}</DialogDescription>
        </DialogHeader>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <FormField id="full_name" label={L("full_name")} required error={errors.full_name?.message}>
            {(aria) => <Input {...aria} {...register("full_name")} maxLength={255} autoFocus />}
          </FormField>

          <FormField id="username" label={L("username")} required error={errors.username?.message}>
            {(aria) => (
              <Input {...aria} {...register("username")} maxLength={150} autoComplete="username" />
            )}
          </FormField>

          <FormField
            id="email"
            label={L("email")}
            error={errors.email?.message}
            description={t("userForm.emailDesc")}
          >
            {(aria) => (
              <Input
                {...aria}
                {...register("email")}
                type="email"
                maxLength={255}
                placeholder="ivanov@npuu.uz"
              />
            )}
          </FormField>

          <FormField
            id="phone"
            label={L("phone")}
            error={errors.phone?.message}
            description={t("userForm.phoneDesc")}
          >
            {(aria) => (
              <Input
                {...aria}
                {...register("phone")}
                type="tel"
                maxLength={32}
                placeholder="+998 90 123 45 67"
              />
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

          {/* Контракт называет колонку "Хеш пароля" (password_hash, наружу не выходит,
             все API-флаги false) — на форме показываем пользователю осмысленную
             подпись "Пароль" для сырого ввода, а не подпись колонки. */}
          <FormField id="password" label={t("userForm.password")} required error={errors.password?.message}>
            {(aria) => (
              <PasswordInput {...aria} {...register("password")} autoComplete="new-password" />
            )}
          </FormField>

          <DialogFooter>
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? t("common.saving") : t("common.create")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
