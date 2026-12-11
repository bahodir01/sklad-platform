import { Controller, type UseFormReturn } from "react-hook-form";
import { Input } from "@/shared/ui/input";
import { Checkbox } from "@/shared/ui/checkbox";
import { FormField } from "@/shared/ui/form-field";
import { useT } from "@/shared/i18n/I18nContext";
import type { UnitFormValues } from "./unit.schema";

interface Props {
  form: UseFormReturn<UnitFormValues>;
  mode: "create" | "update";
}

/** Поля ЕИ (§9.4). is_active — только в правке (api.create=false). */
export function UnitFormFields({ form, mode }: Props) {
  const { t } = useT();
  const {
    register,
    control,
    formState: { errors },
  } = form;

  return (
    <div className="space-y-4">
      <FormField id="code" label={t("unitField.code")} required error={errors.code?.message}>
        {(aria) => <Input {...aria} {...register("code")} maxLength={16} autoFocus />}
      </FormField>

      <FormField id="name" label={t("unitField.name")} required error={errors.name?.message}>
        {(aria) => <Input {...aria} {...register("name")} maxLength={100} />}
      </FormField>

      {mode === "update" ? (
        <Controller
          control={control}
          name="is_active"
          render={({ field }) => (
            <FormField id="is_active" label={t("unitField.isActive")} inline>
              {(aria) => (
                <Checkbox
                  id={aria.id}
                  checked={field.value}
                  onCheckedChange={(v) => field.onChange(v === true)}
                />
              )}
            </FormField>
          )}
        />
      ) : null}
    </div>
  );
}
