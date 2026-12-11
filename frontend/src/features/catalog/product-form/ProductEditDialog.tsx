import { useState } from "react";
import { Pencil } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { useUpdateProduct } from "@/entities/product/api/mutations";
import { useUnitsForResolve } from "@/entities/unit/api/queries";
import type { Product } from "@/entities/product/model/types";
import { Button } from "@/shared/ui/button";
import { Input } from "@/shared/ui/input";
import { FormField } from "@/shared/ui/form-field";
import { StatusSelect } from "@/shared/ui/status-select";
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
import { productUpdateSchema, toProductUpdate, type ProductUpdateValues } from "./product.schema";

/**
 * Правка товара. unit_id в правке ОТСУТСТВУЕТ (api.update=false, К-E): ЕИ
 * показываем СТАТИКОЙ (из кэша units), а не disabled-селектом — условия
 * разблокировки нет. status и остальные update-поля редактируются.
 */
export function ProductEditDialog({ row }: { row: Product }) {
  const { t } = useT();
  const [open, setOpen] = useState(false);
  const mutation = useUpdateProduct();
  const units = useUnitsForResolve();
  const unitLabel =
    units.data?.items.find((u) => u.id === row.unit_id)?.code ?? `#${row.unit_id}`;

  const form = useForm<ProductUpdateValues>({
    resolver: zodResolver(productUpdateSchema),
    defaultValues: { name: row.name, sku: row.sku ?? "", status: row.status },
  });

  const onSubmit = (values: ProductUpdateValues) => {
    mutation.mutate(
      { id: row.id, body: toProductUpdate(values) },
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
        if (next) form.reset({ name: row.name, sku: row.sku ?? "", status: row.status });
      }}
    >
      <DialogTrigger asChild>
        <Button variant="ghost" size="sm" aria-label={t("productForm.editAria", { name: row.name })}>
          <Pencil />
          {t("common.edit")}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("productForm.editTitle")}</DialogTitle>
          <DialogDescription>{t("productForm.editDesc")}</DialogDescription>
        </DialogHeader>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <FormField id="name" label={t("productField.name")} required error={form.formState.errors.name?.message}>
            {(aria) => <Input {...aria} {...form.register("name")} maxLength={255} autoFocus />}
          </FormField>

          {/* ЕИ — статикой: api.update=false, поля в форме нет (§8.2, К-E). */}
          <div className="space-y-1.5">
            <p className="text-sm font-medium leading-none">{t("productField.unitId")}</p>
            <p className="text-sm text-muted-foreground">
              {unitLabel} <span className="italic">{t("productForm.unitStatic")}</span>
            </p>
          </div>

          <FormField id="sku" label={t("productField.sku")} error={form.formState.errors.sku?.message}>
            {(aria) => <Input {...aria} {...form.register("sku")} maxLength={64} />}
          </FormField>

          <Controller
            control={form.control}
            name="status"
            render={({ field }) => (
              <FormField id="status" label={t("productField.status")} error={form.formState.errors.status?.message}>
                {(aria) => (
                  <StatusSelect value={field.value} onChange={field.onChange} aria={aria} />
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
