import { useIntegrations } from "@/entities/integration/api/queries";
import type { IntegrationKind } from "@/entities/integration/model/types";
import { IntegrationCard } from "@/features/integrations/integration-card/IntegrationCard";
import { PageHeader } from "@/shared/ui/page-header";
import { Card, CardContent } from "@/shared/ui/card";
import { Button } from "@/shared/ui/button";
import { useT } from "@/shared/i18n/I18nContext";
import type { TranslationKey } from "@/shared/i18n/translations";

const CARDS: { kind: IntegrationKind; titleKey: TranslationKey; hintKey: TranslationKey }[] = [
  {
    kind: "telegram",
    titleKey: "integrations.telegramTitle",
    hintKey: "integrations.telegramHint",
  },
  {
    kind: "ai_search",
    titleKey: "integrations.aiSearchTitle",
    hintKey: "integrations.aiSearchHint",
  },
];

/**
 * Интеграции (спека15 §5а, admin). Единое место для внешних ключей: бот
 * Telegram (заявки/расходы через чат вместо веб-формы) и ИИ-поиск товара по
 * смыслу (§3a). Одна строка на kind в `integration_settings`, секрет никогда
 * не приходит с сервера в открытом виде — только маска (`masked_secret`).
 */
export function IntegrationsPage() {
  const { t } = useT();
  const query = useIntegrations();
  const byKind = (kind: IntegrationKind) => query.data?.find((i) => i.kind === kind);

  return (
    <section>
      <PageHeader
        breadcrumb={t("integrations.breadcrumb")}
        title={t("integrations.title")}
        subtitle={t("integrations.subtitle")}
      />

      {query.isError ? (
        <Card className="p-5">
          <CardContent className="p-0">
            <p className="mb-3 text-sm text-muted-foreground">{t("integrations.loadError")}</p>
            <Button variant="outline" size="sm" onClick={() => query.refetch()}>
              {t("common.retry")}
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {CARDS.map((c) => (
            <IntegrationCard
              key={c.kind}
              kind={c.kind}
              title={t(c.titleKey)}
              hint={t(c.hintKey)}
              integration={byKind(c.kind)}
              isLoading={query.isLoading}
            />
          ))}
        </div>
      )}
    </section>
  );
}
