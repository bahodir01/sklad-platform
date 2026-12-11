import { useMemo, useState } from "react";
import { Plus } from "lucide-react";
import { Controller, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { useCreateProduct } from "@/entities/product/api/mutations";
import { UnitSelect } from "@/entities/unit/ui/UnitSelect";
import { Button } from "@/shared/ui/button";
import { Input } from "@/shared/ui/input";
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
import { createProductCreateSchema, toProductCreate, type ProductCreateValues } from "./product.schema";

const EMPTY: ProductCreateValues = { name: "", unit_id: 0, sku: "" };

export function ProductCreateDialog() {
  const { t } = useT();
  const [open, setOpen] = useState(false);
  const mutation = useCreateProduct();
  const productCreateSchema = useMemo(() => createProductCreateSchema(t), [t]);
  const form = useForm<ProductCreateValues>({
    resolver: zodResolver(productCreateSchema),
    defaultValues: EMPTY,
  });

  const onSubmit = (values: ProductCreateValues) => {
    mutation.mutate(toProductCreate(values), {
      onSuccess: () => {
        toast.success(t("productForm.created"));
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
          {t("products.addBtn")}
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t("productForm.createTitle")}</DialogTitle>
          <DialogDescription>
            {t("productForm.createDesc")}
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <FormField id="name" label={t("productField.name")} required error={form.formState.errors.name?.message}>
            {(aria) => <Input {...aria} {...form.register("name")} maxLength={255} autoFocus />}
          </FormField>

          <Controller
            control={form.control}
            name="unit_id"
            render={({ field }) => (
              <FormField
                id="unit_id"
                label={t("productField.unitId")}
                required
                error={form.formState.errors.unit_id?.message}
              >
                {(aria) => (
                  <UnitSelect
                    value={field.value || undefined}
                    onChange={field.onChange}
                    aria={aria}
                  />
                )}
              </FormField>
            )}
          />

          <FormField id="sku" label={t("productField.sku")} error={form.formState.errors.sku?.message}>
            {(aria) => <Input {...aria} {...form.register("sku")} maxLength={64} />}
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
