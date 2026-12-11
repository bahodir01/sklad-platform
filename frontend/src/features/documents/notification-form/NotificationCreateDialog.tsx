import { useEffect, useMemo, useState } from "react";
import { useForm, useFieldArray, Controller } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { Plus, Trash2 } from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/shared/ui/dialog";
import { Button } from "@/shared/ui/button";
import { Input } from "@/shared/ui/input";
import { Textarea } from "@/shared/ui/textarea";
import { FormField } from "@/shared/ui/form-field";
import { WarehouseSelect } from "@/entities/warehouse/ui/WarehouseSelect";
import { ProductSelect } from "@/entities/product/ui/ProductSelect";
import { useCreateNotification } from "@/entities/notification/api/mutations";
import type { NotificationCreate } from "@/entities/notification/model/types";
import { applyApiError } from "@/shared/lib/apply-api-error";
import { todayIso } from "@/shared/lib/format";
import { useT } from "@/shared/i18n/I18nContext";
import { usePrintSettings } from "@/entities/print-settings/api";
import { createNotificationSchema, type NotificationFormValues } from "./notification.schema";
import {
  EMPTY_HEADER,
  NOTIFICATION_HEADER_FIELDS,
  NotificationHeaderFields,
} from "./NotificationHeaderFields";

/**
 * Создание уведомления BILDIRISHNOMA (admin, §6.1). Шапка (дата, склад, текст
 * обращения, подразделение, комментарий) + строки товаров. После создания —
 * уведомление появляется в списке со статусом «Черновик/В работе».
 */
export function NotificationCreateDialog() {
  const { t } = useT();
  const [open, setOpen] = useState(false);
  const create = useCreateNotification();
  const notificationSchema = useMemo(() => createNotificationSchema(t), [t]);

  const form = useForm<NotificationFormValues>({
    resolver: zodResolver(notificationSchema),
    defaultValues: {
      date: todayIso(),
      warehouse_id: undefined,
      division_name: "",
      body_text: "",
      comment: "",
      ...EMPTY_HEADER,
      items: [{ product_id: undefined, qty_requested: undefined }] as never,
    },
  });
  const {
    control,
    register,
    handleSubmit,
    reset,
    watch,
    formState: { errors },
  } = form;
  const { fields, append, remove } = useFieldArray({ control, name: "items" });
  const items = watch("items");

  // Шапка по умолчанию — из «Реквизитов бланков»; подставляем при открытии
  // формы, дальше админ правит её под конкретный документ.
  const printSettings = usePrintSettings();
  useEffect(() => {
    if (!open || !printSettings.data) return;
    const ps = printSettings.data;
    for (const f of NOTIFICATION_HEADER_FIELDS) {
      if (!form.getValues(f)) form.setValue(f, ps[f]);
    }
  }, [open, printSettings.data, form]);

  function onSubmit(values: NotificationFormValues) {
    const payload: NotificationCreate = {
      date: values.date,
      warehouse_id: values.warehouse_id,
      body_text: values.body_text,
      division_name: values.division_name,
      comment: values.comment?.trim() ? values.comment.trim() : null,
      addressee_line1: values.addressee_line1,
      addressee_line2: values.addressee_line2,
      sender_line1: values.sender_line1,
      sender_line2: values.sender_line2,
      items: values.items.map((it) => ({
        product_id: it.product_id,
        qty_requested: it.qty_requested,
      })),
    };
    create.mutate(payload, {
      onSuccess: (n) => {
        toast.success(t("notificationForm.created", { number: n.number }));
        reset();
        setOpen(false);
      },
      onError: (e) => applyApiError(e, form.setError),
    });
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(o) => {
        setOpen(o);
        if (!o) reset();
      }}
    >
      <DialogTrigger asChild>
        <Button>
          <Plus className="h-4 w-4" />
          {t("notificationForm.createBtn")}
        </Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{t("notificationForm.createTitle")}</DialogTitle>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <FormField id="date" label={t("notificationForm.date")} required error={errors.date?.message}>
              {(aria) => <Input {...aria} type="date" {...register("date")} />}
            </FormField>

            <Controller
              control={control}
              name="warehouse_id"
              render={({ field }) => (
                <FormField
                  id="warehouse_id"
                  label={t("notificationForm.warehouse")}
                  required
                  error={errors.warehouse_id?.message}
                >
                  {(aria) => (
                    <WarehouseSelect
                      source="active"
                      value={field.value}
                      onChange={field.onChange}
                      aria={aria}
                      placeholder={t("notificationForm.warehousePlaceholder")}
                    />
                  )}
                </FormField>
              )}
            />
          </div>

          <FormField
            id="division_name"
            label={t("notificationForm.division")}
            required
            error={errors.division_name?.message}
          >
            {(aria) => <Input {...aria} {...register("division_name")} maxLength={255} />}
          </FormField>

          <FormField
            id="body_text"
            label={t("notificationForm.bodyText")}
            required
            error={errors.body_text?.message}
            description={t("notificationForm.bodyTextDesc")}
          >
            {(aria) => <Textarea {...aria} {...register("body_text")} rows={3} />}
          </FormField>

          <FormField
            id="comment"
            label={t("notificationForm.comment")}
            error={errors.comment?.message}
            description={t("notificationForm.commentDesc")}
          >
            {(aria) => <Textarea {...aria} {...register("comment")} rows={2} />}
          </FormField>

          <NotificationHeaderFields register={register} errors={errors} />

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium">{t("notificationForm.itemsLabel")}</span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => append({ product_id: undefined, qty_requested: undefined } as never)}
              >
                <Plus className="h-4 w-4" />
                {t("notificationForm.addRow")}
              </Button>
            </div>

            {errors.items?.message ? (
              <p className="text-sm font-medium text-destructive">{errors.items.message}</p>
            ) : null}

            <div className="space-y-2">
              {fields.map((f, i) => {
                const excludeIds = (items ?? [])
                  .map((it) => it?.product_id)
                  .filter((id, idx): id is number => id != null && idx !== i);
                return (
                  <div key={f.id} className="flex items-start gap-2">
                    <div className="flex-1">
                      <Controller
                        control={control}
                        name={`items.${i}.product_id`}
                        render={({ field }) => (
                          <FormField
                            id={`items.${i}.product_id`}
                            label={t("notificationForm.product")}
                            required
                            error={errors.items?.[i]?.product_id?.message}
                          >
                            {(aria) => (
                              <ProductSelect
                                value={field.value}
                                onChange={field.onChange}
                                aria={aria}
                                excludeIds={excludeIds}
                              />
                            )}
                          </FormField>
                        )}
                      />
                    </div>
                    <div className="w-32">
                      <FormField
                        id={`items.${i}.qty_requested`}
                        label={t("notificationForm.qty")}
                        required
                        error={errors.items?.[i]?.qty_requested?.message}
                      >
                        {(aria) => (
                          <Input {...aria} type="number" step="any" min="0" {...register(`items.${i}.qty_requested`)} />
                        )}
                      </FormField>
                    </div>
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      className="mt-6"
                      onClick={() => remove(i)}
                      disabled={fields.length <= 1}
                      aria-label={t("notificationForm.removeItem")}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                );
              })}
            </div>
          </div>

          <DialogFooter>
            <Button type="submit" disabled={create.isPending}>
              {create.isPending ? t("common.saving") : t("notificationForm.submit")}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
