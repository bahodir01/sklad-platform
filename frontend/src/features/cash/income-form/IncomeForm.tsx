import { useMemo } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { Button } from "@/shared/ui/button";
import { Input } from "@/shared/ui/input";
import { Textarea } from "@/shared/ui/textarea";
import { FormField } from "@/shared/ui/form-field";
import { useCreateIncome } from "@/entities/cash/api/mutations";
import type { MoneyIncomeCreate } from "@/entities/cash/model/types";
import { applyApiError } from "@/shared/lib/apply-api-error";
import { todayIso } from "@/shared/lib/format";
import { useT } from "@/shared/i18n/I18nContext";
import { createIncomeSchema, type IncomeFormValues } from "./income.schema";

/**
 * Форма прихода денег в единую кассу (admin, §7.2). При успехе — баланс кассы
 * пересчитывается (инвалидация в мутации), форма сбрасывается.
 */
export function IncomeForm() {
  const { t } = useT();
  const create = useCreateIncome();
  const incomeSchema = useMemo(() => createIncomeSchema(t), [t]);
  const form = useForm<IncomeFormValues>({
    resolver: zodResolver(incomeSchema),
    defaultValues: { amount: undefined, date: todayIso(), comment: "" },
  });
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = form;

  function onSubmit(values: IncomeFormValues) {
    const payload: MoneyIncomeCreate = {
      amount: values.amount,
      date: values.date,
      comment: values.comment?.trim() ? values.comment.trim() : null,
    };
    create.mutate(payload, {
      onSuccess: () => {
        toast.success(t("incomeForm.done"));
        reset({ amount: undefined, date: todayIso(), comment: "" });
      },
      onError: (e) => applyApiError(e, form.setError),
    });
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <FormField id="amount" label={t("incomeForm.amount")} required error={errors.amount?.message}>
          {(aria) => <Input {...aria} type="number" step="any" min="0" className="text-right" {...register("amount")} />}
        </FormField>
        <FormField id="income-date" label={t("incomeForm.date")} required error={errors.date?.message}>
          {(aria) => <Input {...aria} type="date" {...register("date")} />}
        </FormField>
      </div>

      <FormField id="income-comment" label={t("incomeForm.comment")} error={errors.comment?.message}>
        {(aria) => <Textarea {...aria} {...register("comment")} rows={2} placeholder={t("incomeForm.commentPlaceholder")} />}
      </FormField>

      <div className="flex justify-end">
        <Button type="submit" disabled={create.isPending}>
          {create.isPending ? t("incomeForm.submitting") : t("incomeForm.submit")}
        </Button>
      </div>
    </form>
  );
}
