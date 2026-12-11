import { useState } from "react";
import { toast } from "sonner";
import { FileSpreadsheet, FileText } from "lucide-react";
import { Button } from "@/shared/ui/button";
import { exportReport } from "@/entities/report/api/export";
import { ApiError } from "@/shared/api/errors";
import { useT } from "@/shared/i18n/I18nContext";

type Q = Record<string, string | number | boolean | undefined>;

interface ExportButtonsProps {
  path: string;
  name: string;
  params: Q;
  /** Выгрузка недоступна (напр. ДДС без обязательной категории). */
  disabled?: boolean;
}

/** Кнопки экспорта отчёта в xlsx/pdf (ТЗ §8). Качают файл blob'ом. */
export function ExportButtons({ path, name, params, disabled }: ExportButtonsProps) {
  const { t } = useT();
  const [busy, setBusy] = useState<"xlsx" | "pdf" | null>(null);

  async function run(format: "xlsx" | "pdf") {
    setBusy(format);
    try {
      await exportReport(path, name, params, format);
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : t("exportButtons.failed"));
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="flex items-center gap-2">
      <Button variant="outline" size="sm" onClick={() => run("xlsx")} disabled={disabled || busy !== null}>
        <FileSpreadsheet className="h-4 w-4" />
        {busy === "xlsx" ? t("exportButtons.exporting") : t("exportButtons.excel")}
      </Button>
      <Button variant="outline" size="sm" onClick={() => run("pdf")} disabled={disabled || busy !== null}>
        <FileText className="h-4 w-4" />
        {busy === "pdf" ? t("exportButtons.exporting") : t("exportButtons.pdf")}
      </Button>
    </div>
  );
}
