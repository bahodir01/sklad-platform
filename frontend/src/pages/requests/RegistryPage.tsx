import { useRegistry } from "@/entities/request/api/queries";
import { EmployeeCell } from "@/entities/request/ui/EmployeeCell";
import type { RegistryRow } from "@/entities/request/model/types";
import { useWarehouseLookup } from "@/entities/warehouse/lib/use-warehouse-lookup";
import { PageHeader } from "@/shared/ui/page-header";
import { DataTable, type Column } from "@/shared/ui/data-table";
import { TablePagination } from "@/shared/ui/table-pagination";
import { usePageParams } from "@/shared/lib/use-page-params";
import { formatDate, formatDateTime } from "@/shared/lib/format";
import { useT } from "@/shared/i18n/I18nContext";

/**
 * Реестр передачи в бухгалтерию (М4, admin, спека13 §4/ADR-2a). Только
 * переданные заявки (status=submitted). Оба номера: заявки и проводки —
 * бухгалтерия держит бумагу с номером ЗАЯВКИ, в учёте списание под номером
 * ПРОВОДКИ; плюс общий номер реестра передачи.
 */
export function RegistryPage() {
  const { t } = useT();
  const { page, size, setPage } = usePageParams();
  const query = useRegistry({ page, size });
  const wh = useWarehouseLookup();
  const data = query.data;

  const columns: Column<RegistryRow>[] = [
    {
      key: "request_number",
      header: t("registryPage.col.requestNumber"),
      render: (r) => <span className="font-mono text-[12.5px]">{r.request_number}</span>,
    },
    {
      key: "writeoff_number",
      header: t("registryPage.col.writeoffNumber"),
      render: (r) => <span className="font-mono text-[12.5px] text-muted-foreground">{r.writeoff_number}</span>,
    },
    {
      key: "employee",
      header: t("registryPage.col.employee"),
      render: (r) => (
        <EmployeeCell
          employeeId={r.employee_id}
          fullName={r.employee_full_name}
          category={r.employee_category}
        />
      ),
    },
    { key: "warehouse", header: t("registryPage.col.warehouse"), render: (r) => wh.name(r.warehouse_id) },
    { key: "issued_at", header: t("registryPage.col.issued"), render: (r) => formatDateTime(r.issued_at) },
    {
      key: "register_no",
      header: t("registryPage.col.registerNo"),
      render: (r) => <span className="font-mono text-[12.5px]">{r.submitted_register_no ?? "—"}</span>,
    },
    { key: "submitted_at", header: t("registryPage.col.submitted"), render: (r) => formatDate(r.submitted_at) },
  ];

  return (
    <section>
      <PageHeader
        breadcrumb={t("registryPage.breadcrumb")}
        title={t("registryPage.title")}
        subtitle={t("registryPage.subtitle")}
      />
      <div className="rounded-lg border">
        <DataTable
          caption={t("registryPage.caption")}
          columns={columns}
          rows={data?.items ?? []}
          rowKey={(r) => r.request_id}
          isLoading={query.isLoading}
          isError={query.isError}
          onRetry={() => query.refetch()}
          emptyText={t("registryPage.empty")}
        />
      </div>
      {data ? (
        <TablePagination
          page={data.page}
          size={data.size}
          total={data.total}
          pages={data.pages}
          onPageChange={setPage}
        />
      ) : null}
    </section>
  );
}
