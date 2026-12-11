import { toast } from "sonner";
import { CheckCircle2 } from "lucide-react";
import { useMyRequests } from "@/entities/request/api/queries";
import { useConfirmRequest } from "@/entities/request/api/mutations";
import { RequestStatusBadge } from "@/entities/request/ui/RequestStatusBadge";
import type { RequestListItem } from "@/entities/request/model/types";
import { useWarehouseLookup } from "@/entities/warehouse/lib/use-warehouse-lookup";
import { RequestCreateDialog } from "@/features/requests/request-form/RequestCreateDialog";
import { PageHeader } from "@/shared/ui/page-header";
import { DataTable, type Column } from "@/shared/ui/data-table";
import { TablePagination } from "@/shared/ui/table-pagination";
import { Button } from "@/shared/ui/button";
import { ApiError } from "@/shared/api/errors";
import { useT } from "@/shared/i18n/I18nContext";
import { usePageParams } from "@/shared/lib/use-page-params";
import { formatDate } from "@/shared/lib/format";

/**
 * «Мои заявки» (teacher/worker, §5.1). Список своих заявок + подтверждение
 * черновика (draft→to_issue, спека13 §2): после подтверждения заявка уходит к
 * администратору на выдачу со склада.
 */
export function MyRequestsPage() {
  const { t } = useT();
  const { page, size, setPage } = usePageParams();
  const query = useMyRequests({ page, size });
  const wh = useWarehouseLookup();
  const confirm = useConfirmRequest();
  const data = query.data;

  function handleConfirm(id: number, number: string) {
    confirm.mutate(id, {
      onSuccess: () => toast.success(t("myRequests.confirmed", { number })),
      onError: (e) => toast.error(e instanceof ApiError ? e.message : t("myRequests.confirmFailed")),
    });
  }

  const columns: Column<RequestListItem>[] = [
    {
      key: "number",
      header: t("myRequests.col.number"),
      render: (r) => <span className="font-mono text-[12.5px]">{r.number}</span>,
    },
    { key: "warehouse", header: t("myRequests.col.warehouse"), render: (r) => wh.name(r.warehouse_id) },
    { key: "created_at", header: t("myRequests.col.created"), render: (r) => formatDate(r.created_at) },
    { key: "status", header: t("myRequests.col.status"), render: (r) => <RequestStatusBadge status={r.status} /> },
  ];

  return (
    <section>
      <PageHeader
        breadcrumb={`${t("nav.myRequests")}`}
        title={t("myRequests.title")}
        subtitle={t("myRequests.subtitle")}
        actions={<RequestCreateDialog />}
      />
      <div className="rounded-lg border">
        <DataTable
          caption={t("myRequests.title")}
          columns={columns}
          rows={data?.items ?? []}
          rowKey={(r) => r.id}
          isLoading={query.isLoading}
          isError={query.isError}
          onRetry={() => query.refetch()}
          emptyText={t("myRequests.empty")}
          emptyAction={<RequestCreateDialog />}
          rowActions={(r) =>
            r.status === "draft" ? (
              <Button
                size="sm"
                onClick={() => handleConfirm(r.id, r.number)}
                disabled={confirm.isPending}
              >
                <CheckCircle2 className="h-4 w-4" />
                {t("myRequests.confirm")}
              </Button>
            ) : (
              <span className="text-xs text-muted-foreground">—</span>
            )
          }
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
