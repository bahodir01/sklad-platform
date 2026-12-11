import { useSupportMessages } from "@/entities/support-message/api/queries";
import type { SupportMessage } from "@/entities/support-message/model/types";
import { PageHeader } from "@/shared/ui/page-header";
import { Badge } from "@/shared/ui/badge";
import { DataTable, type Column } from "@/shared/ui/data-table";
import { TablePagination } from "@/shared/ui/table-pagination";
import { usePageParams } from "@/shared/lib/use-page-params";
import { formatDateTime } from "@/shared/lib/format";
import { useT } from "@/shared/i18n/I18nContext";

/**
 * Журнал IT-поддержки (вне спека15, admin, только чтение). Обращение создаёт
 * бот через кнопку «IT-проблема» и пересылает в служебную группу
 * (integration_settings.support_group_chat_id); ответ — тем же ботом, когда
 * кто-то в группе отвечает reply на пересланное сообщение (см.
 * app/bot/handlers.py:support_group_reply). Этот экран ничего не создаёт и
 * не правит — только показывает, что уже произошло в Telegram.
 */
export function SupportMessagesPage() {
  const { t } = useT();
  const { page, size, setPage } = usePageParams();
  const query = useSupportMessages({ page, size });
  const data = query.data;

  const columns: Column<SupportMessage>[] = [
    { key: "created_at", header: t("support.col.when"), render: (r) => formatDateTime(r.created_at) },
    { key: "author", header: t("support.col.author"), render: (r) => r.user_full_name },
    {
      key: "message_text",
      header: t("support.col.message"),
      render: (r) => <span className="whitespace-pre-wrap">{r.message_text}</span>,
    },
    {
      key: "status",
      header: t("support.col.status"),
      render: (r) =>
        r.replied_at ? (
          <Badge variant="success">{t("support.replied")}</Badge>
        ) : (
          <Badge variant="muted">{t("support.notReplied")}</Badge>
        ),
    },
    {
      key: "reply_text",
      header: t("support.col.reply"),
      render: (r) =>
        r.reply_text ? (
          <span className="whitespace-pre-wrap">{r.reply_text}</span>
        ) : (
          <span className="text-muted-foreground">—</span>
        ),
    },
  ];

  return (
    <section>
      <PageHeader
        breadcrumb={t("support.breadcrumb")}
        title={t("support.title")}
        subtitle={t("support.subtitle")}
      />
      <div className="rounded-lg border">
        <DataTable
          caption={t("support.caption")}
          columns={columns}
          rows={data?.items ?? []}
          rowKey={(r) => r.id}
          isLoading={query.isLoading}
          isError={query.isError}
          onRetry={() => query.refetch()}
          emptyText={t("support.empty")}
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
