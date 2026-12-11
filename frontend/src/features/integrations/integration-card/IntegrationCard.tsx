import { useEffect, useMemo, useState } from "react";
import { PowerOff } from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import {
  useUpdateIntegration,
  useDisableIntegration,
  useUpdateTelegramSupportGroup,
  useUpdateTelegramKampusService,
} from "@/entities/integration/api/mutations";
import type { Integration, IntegrationKind } from "@/entities/integration/model/types";
import { Badge } from "@/shared/ui/badge";
import { Button } from "@/shared/ui/button";
import { Input } from "@/shared/ui/input";
import { PasswordInput } from "@/shared/ui/password-input";
import { FormField } from "@/shared/ui/form-field";
import { Card, CardContent, CardHeader, CardTitle } from "@/shared/ui/card";
import { Skeleton } from "@/shared/ui/skeleton";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/shared/ui/alert-dialog";
import { applyApiError } from "@/shared/lib/apply-api-error";
import { formatDateTime } from "@/shared/lib/format";
import { useT } from "@/shared/i18n/I18nContext";
import {
  createIntegrationSecretSchema,
  type IntegrationSecretFormValues,
} from "./integration-secret.schema";
import {
  createTelegramSupportGroupSchema,
  type TelegramSupportGroupFormValues,
} from "./telegram-support-group.schema";

interface IntegrationCardProps {
  kind: IntegrationKind;
  /** Заголовок карточки (напр. «Telegram-бот»). */
  title: string;
  /** Строка данных с сервера для этого kind; undefined, пока список ещё грузится. */
  integration: Integration | undefined;
  isLoading: boolean;
  /** Пояснение под карточкой — откуда взять значение секрета (§5а). */
  hint: string;
}

const EMPTY: IntegrationSecretFormValues = { secret: "" };

/**
 * Карточка одной интеграции (спека15 §5а): статус + display_name/masked_secret/
 * updated_at из GET /admin/integrations, поле нового секрета + «Сохранить и
 * проверить» (PUT — сервер проверяет секрет ДО сохранения, 422 с текстом
 * ошибки сервера как есть — через applyApiError), «Отключить» (POST disable,
 * с подтверждением). Секрет никогда не приходит с сервера в открытом виде —
 * это поле всегда пустое при открытии, не «редактирование» существующего
 * значения.
 */
export function IntegrationCard({ kind, title, integration, isLoading, hint }: IntegrationCardProps) {
  const { t } = useT();
  const [disableOpen, setDisableOpen] = useState(false);
  const update = useUpdateIntegration();
  const disable = useDisableIntegration();
  const integrationSecretSchema = useMemo(() => createIntegrationSecretSchema(t), [t]);
  const form = useForm<IntegrationSecretFormValues>({
    resolver: zodResolver(integrationSecretSchema),
    defaultValues: EMPTY,
  });
  const {
    register,
    formState: { errors },
  } = form;

  // IT-поддержка бота (вне спека15, только kind="telegram"): chat_id
  // служебной группы — в отличие от секрета, это НЕ маска, сервер отдаёт
  // значение как есть, поэтому поле можно предзаполнить и синхронизировать
  // при каждом обновлении integration (напр. после сохранения с другой
  // вкладки/устройства).
  const supportGroup = useUpdateTelegramSupportGroup();
  const telegramSupportGroupSchema = useMemo(() => createTelegramSupportGroupSchema(t), [t]);
  const groupForm = useForm<TelegramSupportGroupFormValues>({
    resolver: zodResolver(telegramSupportGroupSchema),
    defaultValues: { chat_id: "" },
  });
  useEffect(() => {
    if (kind === "telegram" && integration) {
      groupForm.reset({
        chat_id: integration.support_group_chat_id != null ? String(integration.support_group_chat_id) : "",
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [kind, integration?.support_group_chat_id]);

  const {
    register: registerGroup,
    formState: { errors: groupErrors },
  } = groupForm;

  // Кнопка «Kampus service» в меню бота (только kind="telegram"): ссылка на
  // отдельный бот. Не секрет — предзаполняем текущим значением с сервера.
  const kampusService = useUpdateTelegramKampusService();
  const [kampusLink, setKampusLink] = useState("");
  useEffect(() => {
    if (kind === "telegram" && integration) setKampusLink(integration.kampus_service_link ?? "");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [kind, integration?.kampus_service_link]);

  const onSubmitKampus = (e: React.FormEvent) => {
    e.preventDefault();
    const value = kampusLink.trim();
    kampusService.mutate(
      { link: value === "" ? null : value },
      {
        onSuccess: (saved) => {
          setKampusLink(saved.kampus_service_link ?? "");
          toast.success(value === "" ? t("integrationCard.kampusCleared") : t("integrationCard.kampusSaved"));
        },
        onError: (error) => applyApiError(error),
      },
    );
  };

  const onSubmitGroup = (values: TelegramSupportGroupFormValues) => {
    const trimmed = values.chat_id.trim();
    supportGroup.mutate(
      { chatId: trimmed === "" ? null : Number(trimmed) },
      {
        onSuccess: () => {
          toast.success(trimmed === "" ? t("integrationCard.groupCleared") : t("integrationCard.groupSaved"));
        },
        onError: (error) => applyApiError(error, groupForm.setError),
      },
    );
  };

  const onSubmit = (values: IntegrationSecretFormValues) => {
    update.mutate(
      { kind, secret: values.secret },
      {
        onSuccess: () => {
          toast.success(t("integrationCard.saved", { title }));
          form.reset(EMPTY);
        },
        onError: (error) => applyApiError(error, form.setError),
      },
    );
  };

  const handleDisable = () => {
    disable.mutate(
      { kind },
      {
        onSuccess: () => {
          setDisableOpen(false);
          toast.success(t("integrationCard.disabledToast", { title }));
        },
        onError: (error) => applyApiError(error),
      },
    );
  };

  if (isLoading || !integration) {
    return (
      <Card>
        <CardHeader>
          <Skeleton className="h-5 w-40" />
        </CardHeader>
        <CardContent className="space-y-3">
          <Skeleton className="h-9 w-full" />
          <Skeleton className="h-4 w-2/3" />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-3 space-y-0">
        <CardTitle className="text-base">{title}</CardTitle>
        <Badge variant={integration.is_enabled ? "success" : "muted"}>
          {integration.is_enabled ? t("integrationCard.enabled") : t("integrationCard.disabledStatus")}
        </Badge>
      </CardHeader>
      <CardContent className="space-y-4">
        <dl className="space-y-1 text-sm">
          {integration.display_name ? (
            <div className="flex justify-between gap-3">
              <dt className="text-muted-foreground">{t("integrationCard.name")}</dt>
              <dd className="font-medium">{integration.display_name}</dd>
            </div>
          ) : null}
          {integration.masked_secret ? (
            <div className="flex justify-between gap-3">
              <dt className="text-muted-foreground">{t("integrationCard.secret")}</dt>
              <dd className="font-mono">{integration.masked_secret}</dd>
            </div>
          ) : null}
          <div className="flex justify-between gap-3">
            <dt className="text-muted-foreground">{t("integrationCard.updated")}</dt>
            <dd>{formatDateTime(integration.updated_at)}</dd>
          </div>
        </dl>

        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-3" noValidate>
          <FormField
            id={`${kind}-secret`}
            label={t("integrationCard.newSecret")}
            required
            error={errors.secret?.message}
          >
            {(aria) => (
              <PasswordInput
                {...aria}
                {...register("secret")}
                autoComplete="off"
                placeholder={integration.masked_secret ?? t("integrationCard.secretPlaceholder")}
              />
            )}
          </FormField>

          <div className="flex flex-wrap items-center gap-2">
            <Button type="submit" size="sm" disabled={update.isPending}>
              {update.isPending ? t("integrationCard.verifying") : t("integrationCard.saveAndVerify")}
            </Button>

            {integration.is_enabled ? (
              <AlertDialog open={disableOpen} onOpenChange={setDisableOpen}>
                <AlertDialogTrigger asChild>
                  <Button type="button" variant="outline" size="sm">
                    <PowerOff />
                    {t("integrationCard.disable")}
                  </Button>
                </AlertDialogTrigger>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>{t("integrationCard.disableTitle", { title })}</AlertDialogTitle>
                    <AlertDialogDescription>
                      {t("integrationCard.disableDesc")}
                    </AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel disabled={disable.isPending}>{t("common.cancel")}</AlertDialogCancel>
                    <AlertDialogAction
                      onClick={(e) => {
                        e.preventDefault();
                        handleDisable();
                      }}
                      disabled={disable.isPending}
                    >
                      {t("integrationCard.disable")}
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            ) : null}
          </div>
        </form>

        {kind === "telegram" ? (
          <form
            onSubmit={groupForm.handleSubmit(onSubmitGroup)}
            className="space-y-3 border-t pt-4"
            noValidate
          >
            <FormField
              id="telegram-support-group-chat-id"
              label={t("integrationCard.supportGroupLabel")}
              error={groupErrors.chat_id?.message}
            >
              {(aria) => (
                <Input
                  {...aria}
                  {...registerGroup("chat_id")}
                  inputMode="numeric"
                  autoComplete="off"
                  placeholder={t("integrationCard.supportGroupPlaceholder")}
                />
              )}
            </FormField>
            <Button type="submit" size="sm" variant="outline" disabled={supportGroup.isPending}>
              {supportGroup.isPending ? t("common.saving") : t("integrationCard.saveGroup")}
            </Button>
            <p className="text-xs text-muted-foreground">
              {t("integrationCard.groupHint")}
            </p>
          </form>
        ) : null}

        {kind === "telegram" ? (
          <form onSubmit={onSubmitKampus} className="space-y-3 border-t pt-4" noValidate>
            <FormField id="telegram-kampus-service-link" label={t("integrationCard.kampusLabel")}>
              {(aria) => (
                <Input
                  {...aria}
                  value={kampusLink}
                  onChange={(e) => setKampusLink(e.target.value)}
                  autoComplete="off"
                  placeholder={t("integrationCard.kampusPlaceholder")}
                />
              )}
            </FormField>
            <Button type="submit" size="sm" variant="outline" disabled={kampusService.isPending}>
              {kampusService.isPending ? t("common.saving") : t("integrationCard.kampusSave")}
            </Button>
            <p className="text-xs text-muted-foreground">{t("integrationCard.kampusHint")}</p>
          </form>
        ) : null}

        <p className="text-xs text-muted-foreground">{hint}</p>
      </CardContent>
    </Card>
  );
}
