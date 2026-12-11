import { useEffect, useMemo } from "react";
import { useForm, useWatch } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import {
  usePrintSettings,
  useUpdatePrintSettings,
  type PrintSettingsUpdate,
} from "@/entities/print-settings/api";
import { PageHeader } from "@/shared/ui/page-header";
import { Card } from "@/shared/ui/card";
import { Input } from "@/shared/ui/input";
import { Button } from "@/shared/ui/button";
import { FormField } from "@/shared/ui/form-field";
import { Skeleton } from "@/shared/ui/skeleton";
import { applyApiError } from "@/shared/lib/apply-api-error";
import { formatDateTime } from "@/shared/lib/format";
import { useT } from "@/shared/i18n/I18nContext";
import type { TranslationKey } from "@/shared/i18n/translations";

const FIELDS = [
  "addressee_line1",
  "addressee_line2",
  "sender_line1",
  "sender_line2",
  "signer_position",
  "signer_name",
] as const;

type FieldName = (typeof FIELDS)[number];

const LABEL: Record<FieldName, TranslationKey> = {
  addressee_line1: "printSettings.addresseeLine1",
  addressee_line2: "printSettings.addresseeLine2",
  sender_line1: "printSettings.senderLine1",
  sender_line2: "printSettings.senderLine2",
  signer_position: "printSettings.signerPosition",
  signer_name: "printSettings.signerName",
};

const GROUPS: { title: TranslationKey; fields: FieldName[] }[] = [
  { title: "printSettings.addressee", fields: ["addressee_line1", "addressee_line2"] },
  { title: "printSettings.sender", fields: ["sender_line1", "sender_line2"] },
  { title: "printSettings.signature", fields: ["signer_position", "signer_name"] },
];

function createSchema(t: (key: TranslationKey) => string) {
  const line = z.string().trim().min(1, t("printSettings.err.required")).max(255);
  return z.object(Object.fromEntries(FIELDS.map((f) => [f, line])) as Record<FieldName, typeof line>);
}

const EMPTY: PrintSettingsUpdate = {
  addressee_line1: "",
  addressee_line2: "",
  sender_line1: "",
  sender_line2: "",
  signer_position: "",
  signer_name: "",
};

/**
 * Реквизиты бланков (admin): шапка «кому / от кого» и подпись, которые
 * печатаются на уведомлении BILDIRISHNOMA, бланке расхода и листе на подпись.
 * Справа — живой предпросмотр в гарнитуре и раскладке бланка, чтобы окончания
 * (-ga / -dan) проверялись глазами до сохранения.
 */
export function PrintSettingsPage() {
  const { t } = useT();
  const query = usePrintSettings();
  const update = useUpdatePrintSettings();
  const schema = useMemo(() => createSchema(t), [t]);

  const form = useForm<PrintSettingsUpdate>({ resolver: zodResolver(schema), defaultValues: EMPTY });
  const {
    register,
    control,
    reset,
    formState: { errors, isDirty },
  } = form;
  const values = useWatch({ control });

  useEffect(() => {
    if (query.data) {
      const { updated_at: _ignored, ...rest } = query.data;
      reset(rest);
    }
  }, [query.data, reset]);

  function onSubmit(body: PrintSettingsUpdate) {
    update.mutate(body, {
      onSuccess: (data) => {
        const { updated_at: _ignored, ...rest } = data;
        reset(rest);
        toast.success(t("printSettings.saved"));
      },
      onError: (e) => applyApiError(e, form.setError),
    });
  }

  return (
    <section>
      <PageHeader
        breadcrumb={t("printSettings.breadcrumb")}
        title={t("printSettings.title")}
        subtitle={t("printSettings.subtitle")}
      />

      {query.isError ? (
        <Card className="p-5 text-sm text-muted-foreground">{t("printSettings.loadError")}</Card>
      ) : (
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,420px)]">
          <Card className="p-5">
            {query.isLoading ? (
              <div className="space-y-3">
                <Skeleton className="h-9 w-full" />
                <Skeleton className="h-9 w-full" />
                <Skeleton className="h-9 w-2/3" />
              </div>
            ) : (
              <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6" noValidate>
                {GROUPS.map((g) => (
                  <fieldset key={g.title} className="space-y-3">
                    <legend className="mb-1 text-sm font-semibold">{t(g.title)}</legend>
                    {g.fields.map((f) => (
                      <FormField key={f} id={f} label={t(LABEL[f])} required error={errors[f]?.message}>
                        {(aria) => <Input {...aria} {...register(f)} maxLength={255} />}
                      </FormField>
                    ))}
                  </fieldset>
                ))}

                <p className="text-xs text-muted-foreground">{t("printSettings.suffixHint")}</p>

                <div className="flex flex-wrap items-center justify-between gap-3">
                  <span className="text-xs text-muted-foreground">
                    {query.data ? t("printSettings.updatedAt", { date: formatDateTime(query.data.updated_at) }) : null}
                  </span>
                  <Button type="submit" disabled={update.isPending || !isDirty}>
                    {update.isPending ? t("printSettings.saving") : t("printSettings.save")}
                  </Button>
                </div>
              </form>
            )}
          </Card>

          <div className="space-y-2">
            <h2 className="text-sm font-semibold text-muted-foreground">{t("printSettings.preview")}</h2>
            {/* Бумага всегда белая — это лист A4, а не элемент интерфейса. */}
            <div
              className="rounded-sm bg-white p-6 text-black shadow-md"
              style={{ fontFamily: '"Times New Roman", Tinos, "Liberation Serif", serif', fontSize: 15, lineHeight: 1.2 }}
            >
              <div className="ml-auto w-[62%] text-center">
                <p>{values.addressee_line1 || "—"}</p>
                <p>{values.addressee_line2 || "—"}</p>
                <p className="mt-3">{values.sender_line1 || "—"}</p>
                <p>{values.sender_line2 || "—"}</p>
              </div>
              <p className="mt-8 text-center font-bold tracking-wide">BILDIRISHNOMA</p>
              <div className="mt-3 space-y-1.5" aria-hidden="true">
                <div className="h-2 rounded bg-neutral-200" />
                <div className="h-2 w-11/12 rounded bg-neutral-200" />
                <div className="h-2 w-4/5 rounded bg-neutral-200" />
              </div>
              <div className="mt-10 flex justify-between gap-4">
                <span>{values.signer_position || "—"}</span>
                <span className="text-right">{values.signer_name || "—"}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
