import { useState } from "react";
import { PageHeader } from "@/shared/ui/page-header";
import { cn } from "@/shared/lib/utils";
import { useT } from "@/shared/i18n/I18nContext";
import type { TranslationKey } from "@/shared/i18n/translations";
import { BalancesReport } from "./BalancesReport";
import { UnpurchasedReport } from "./UnpurchasedReport";
import { MovementsReport } from "./MovementsReport";
import { CashflowReport } from "./CashflowReport";

type Tab = "balances" | "unpurchased" | "movements" | "cashflow";

const TABS: { id: Tab; labelKey: TranslationKey }[] = [
  { id: "balances", labelKey: "reports.tab.balances" },
  { id: "unpurchased", labelKey: "reports.tab.unpurchased" },
  { id: "movements", labelKey: "reports.tab.movements" },
  { id: "cashflow", labelKey: "reports.tab.cashflow" },
];

/**
 * Отчёты (М6, admin, §8). Четыре отчёта в табах: остатки, недокупленное,
 * история движений, ДДС. Каждый — свои фильтры, таблица и экспорт xlsx/pdf.
 * Активный отчёт рендерится один — чтобы не бить бэкенд всеми запросами разом.
 */
export function ReportsPage() {
  const { t } = useT();
  const [tab, setTab] = useState<Tab>("balances");

  return (
    <section>
      <PageHeader
        breadcrumb={t("reports.title")}
        title={t("reports.title")}
        subtitle={t("reports.subtitle")}
      />

      <div className="mb-5 flex flex-wrap gap-1 border-b" role="tablist" aria-label={t("reports.title")}>
        {TABS.map((tb) => (
          <button
            key={tb.id}
            type="button"
            role="tab"
            aria-selected={tab === tb.id}
            onClick={() => setTab(tb.id)}
            className={cn(
              "-mb-px border-b-2 px-4 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring",
              tab === tb.id
                ? "border-primary text-foreground"
                : "border-transparent text-muted-foreground hover:text-foreground",
            )}
          >
            {t(tb.labelKey)}
          </button>
        ))}
      </div>

      {tab === "balances" && <BalancesReport />}
      {tab === "unpurchased" && <UnpurchasedReport />}
      {tab === "movements" && <MovementsReport />}
      {tab === "cashflow" && <CashflowReport />}
    </section>
  );
}
