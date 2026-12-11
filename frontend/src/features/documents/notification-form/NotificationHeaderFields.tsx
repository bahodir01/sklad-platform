import type { FieldErrors, UseFormRegister } from "react-hook-form";
import { Input } from "@/shared/ui/input";
import { FormField } from "@/shared/ui/form-field";
import { useT } from "@/shared/i18n/I18nContext";
import type { TranslationKey } from "@/shared/i18n/translations";
import type { NotificationFormValues } from "./notification.schema";

export const NOTIFICATION_HEADER_FIELDS = [
  "addressee_line1",
  "addressee_line2",
  "sender_line1",
  "sender_line2",
] as const;

type HeaderField = (typeof NOTIFICATION_HEADER_FIELDS)[number];

export const EMPTY_HEADER: Record<HeaderField, string> = {
  addressee_line1: "",
  addressee_line2: "",
  sender_line1: "",
  sender_line2: "",
};

const COLUMNS: { title: TranslationKey; fields: [HeaderField, TranslationKey][] }[] = [
  {
    title: "notificationForm.headerAddressee",
    fields: [
      ["addressee_line1", "notificationForm.addresseeLine1"],
      ["addressee_line2", "notificationForm.addresseeLine2"],
    ],
  },
  {
    title: "notificationForm.headerSender",
    fields: [
      ["sender_line1", "notificationForm.senderLine1"],
      ["sender_line2", "notificationForm.senderLine2"],
    ],
  },
];

/**
 * Шапка бланка BILDIRISHNOMA («кому / от кого») — своя у каждого уведомления.
 * Общая для диалогов создания и правки; значения по умолчанию в создании
 * подставляются из «Реквизитов бланков».
 */
export function NotificationHeaderFields({
  register,
  errors,
}: {
  register: UseFormRegister<NotificationFormValues>;
  errors: FieldErrors<NotificationFormValues>;
}) {
  const { t } = useT();
  return (
    <fieldset className="space-y-3 rounded-md border p-3">
      <legend className="px-1 text-sm font-medium">{t("notificationForm.header")}</legend>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {COLUMNS.map((col) => (
          <div key={col.title} className="space-y-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{t(col.title)}</p>
            {col.fields.map(([name, label]) => (
              <FormField key={name} id={name} label={t(label)} required error={errors[name]?.message}>
                {(aria) => <Input {...aria} {...register(name)} maxLength={255} />}
              </FormField>
            ))}
          </div>
        ))}
      </div>
      <p className="text-xs text-muted-foreground">{t("notificationForm.headerHint")}</p>
    </fieldset>
  );
}
