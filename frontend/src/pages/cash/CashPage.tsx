import { useCashDesks } from "@/entities/cash/api/queries";
import { cashDeskLabel } from "@/entities/cash/model/types";
import { IncomeForm } from "@/features/cash/income-form/IncomeForm";
import { PageHeader } from "@/shared/ui/page-header";
import { KpiCard } from "@/shared/ui/kpi-card";
import { Card } from "@/shared/ui/card";
import { Skeleton } from "@/shared/ui/skeleton";
import { Button } from "@/shared/ui/button";
import { formatMoneyStr } from "@/shared/lib/format";
import { useT } from "@/shared/i18n/I18nContext";

/**
 * Кассы (М5, admin, §7.2). Балансы обеих касс (учителей/работников, GET
 * /cash/desks) + форма прихода. Расход проводит сотрудник у себя («Мои расходы»);
 * здесь его нет — деньги тратит не администратор (§7.3).
 */
export function CashPage() {
  const { t } = useT();
  const desks = useCashDesks();

  return (
    <section>
      <PageHeader
        breadcrumb={t("cash.breadcrumb")}
        title={t("cash.title")}
        subtitle={t("cash.subtitle")}
      />

      <div className="mb-6 grid grid-cols-1 gap-3.5 sm:grid-cols-2">
        {desks.isLoading ? (
          <>
            <Skeleton className="h-24 w-full rounded-xl" />
            <Skeleton className="h-24 w-full rounded-xl" />
          </>
        ) : desks.isError ? (
          <Card className="p-5 sm:col-span-2">
            <p className="mb-3 text-sm text-muted-foreground">{t("cash.loadError")}</p>
            <Button variant="outline" size="sm" onClick={() => desks.refetch()}>
              {t("common.retry")}
            </Button>
          </Card>
        ) : (
          (desks.data ?? []).map((d) => (
            <KpiCard
              key={d.id}
              label={cashDeskLabel(d.type, t)}
              value={formatMoneyStr(d.balance)}
              meta={t("cash.currentBalance")}
              dot="accent"
              accent
            />
          ))
        )}
      </div>

      <Card className="max-w-3xl p-5">
        <h2 className="mb-4 text-sm font-semibold">{t("cash.replenish")}</h2>
        <IncomeForm />
      </Card>
    </section>
  );
}
