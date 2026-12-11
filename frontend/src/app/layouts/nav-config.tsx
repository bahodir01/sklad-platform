import {
  Printer,
  ClipboardList,
  FileText,
  Wallet,
  Bell,
  PlusCircle,
  ArrowLeftRight,
  BarChart3,
  Package,
  Ruler,
  Warehouse,
  PackageMinus,
  Coins,
  Send,
  Network,
  Users,
  Plug,
  LifeBuoy,
  Stamp,
  Megaphone,
  type LucideIcon,
} from "lucide-react";
import type { UserRole } from "@/shared/api/model-types";
import { ROUTES } from "@/shared/config/routes";
import type { TranslationKey } from "@/shared/i18n/translations";

/**
 * URL графа codebase-memory (родной UI индексатора). Настраивается через
 * VITE_CODEBASE_GRAPH_URL; дефолт — локальный dev-порт индексатора. В проде,
 * если сервис не поднят, пункт можно скрыть, задав пустую строку.
 */
export const CODEBASE_GRAPH_URL: string =
  import.meta.env.VITE_CODEBASE_GRAPH_URL ?? "http://localhost:9749";

export interface NavItem {
  label: string;
  /** Вне спека15: если задан, AppSidebar рендерит перевод (ru|uz) вместо
   * `label` — заполнено только для экранов, переведённых в Фазе 1. */
  labelKey?: TranslationKey;
  to: string;
  icon: LucideIcon;
  /** Роли, которым пункт виден. undefined — виден всем аутентифицированным. */
  roles?: UserRole[];
  /** Динамический бейдж-счётчик. 'toPrint' — очередь печати (admin, AP-3). */
  badgeKey?: "toPrint";
  /** Внешняя ссылка (открывается в новой вкладке), а не роут приложения. */
  external?: boolean;
}

export interface NavSection {
  /** Заголовок группы (undefined — верхние пункты без группы). */
  title?: string;
  /** Вне спека15: если задан, AppSidebar рендерит перевод вместо `title`. */
  titleKey?: TranslationKey;
  items: NavItem[];
}

/**
 * Конфиг навигации (макет заказчика), теперь по ролям. Разделы «Документы»,
 * «Деньги», «Отчёты» и очередь «К печати» — только admin; «Мои заявки»/«Мои
 * расходы» — только сотрудник; «Справочники» — всем (чтение любой ролью).
 * Фильтрация по роли и подстановка бейджа — в AppSidebar.
 */
export const NAV_SECTIONS: NavSection[] = [
  {
    items: [
      { label: "Выдачи товара", labelKey: "nav.toPrint", to: ROUTES.toPrint, icon: Printer, roles: ["admin"], badgeKey: "toPrint" },
      { label: "Реестр передачи", labelKey: "nav.registry", to: ROUTES.registry, icon: ClipboardList, roles: ["admin"] },
      { label: "Мои заявки", labelKey: "nav.myRequests", to: ROUTES.myRequests, icon: FileText, roles: ["teacher", "worker"] },
      { label: "Мои расходы", labelKey: "nav.myExpenses", to: ROUTES.myExpenses, icon: Wallet, roles: ["teacher", "worker"] },
    ],
  },
  {
    title: "Документы",
    titleKey: "nav.documentsSection",
    items: [
      { label: "Уведомления", labelKey: "nav.notifications", to: ROUTES.notifications, icon: Bell, roles: ["admin"] },
      { label: "Приобретения", labelKey: "nav.acquisitions", to: ROUTES.acquisitions, icon: PlusCircle, roles: ["admin"] },
      { label: "Перемещения", labelKey: "nav.transfers", to: ROUTES.transfers, icon: ArrowLeftRight, roles: ["admin"] },
      { label: "Списание (порча/брак)", labelKey: "nav.writeoffs", to: ROUTES.writeoffs, icon: PackageMinus, roles: ["admin"] },
    ],
  },
  {
    title: "Деньги",
    titleKey: "nav.moneySection",
    items: [
      { label: "Кассы", labelKey: "nav.cash", to: ROUTES.cash, icon: Coins, roles: ["admin"] },
      { label: "Передача расходов", labelKey: "nav.cashExpenses", to: ROUTES.cashExpenses, icon: Send, roles: ["admin"] },
    ],
  },
  {
    title: "Отчёты",
    titleKey: "nav.reportsSection",
    items: [{ label: "Отчёты", labelKey: "nav.reports", to: ROUTES.reports, icon: BarChart3, roles: ["admin"] }],
  },
  {
    title: "Администрирование",
    titleKey: "nav.adminSection",
    items: [
      { label: "Пользователи", labelKey: "nav.users", to: ROUTES.users, icon: Users, roles: ["admin"] },
      { label: "Интеграции", labelKey: "nav.integrations", to: ROUTES.integrations, icon: Plug, roles: ["admin"] },
      { label: "Рассылка в группы", labelKey: "nav.groupNotifier", to: ROUTES.groupNotifier, icon: Megaphone, roles: ["admin"] },
      { label: "Реквизиты бланков", labelKey: "nav.printSettings", to: ROUTES.printSettings, icon: Stamp, roles: ["admin"] },
      { label: "Журнал IT-поддержки", labelKey: "nav.supportMessages", to: ROUTES.supportMessages, icon: LifeBuoy, roles: ["admin"] },
    ],
  },
  {
    title: "Справочники",
    titleKey: "nav.catalogSection",
    items: [
      { label: "Номенклатура", labelKey: "nav.products", to: ROUTES.products, icon: Package },
      { label: "Единицы измерения", labelKey: "nav.units", to: ROUTES.units, icon: Ruler },
      { label: "Склады", labelKey: "nav.warehouses", to: ROUTES.warehouses, icon: Warehouse },
      { label: "Типы расхода товара", labelKey: "nav.expenseTypes", to: ROUTES.expenseTypes, icon: PackageMinus },
      { label: "Виды расхода денег", labelKey: "nav.expenseCategories", to: ROUTES.expenseCategories, icon: Coins },
    ],
  },
  {
    title: "Разработка",
    titleKey: "nav.devSection",
    items: [
      {
        label: "Граф кодовой базы",
        labelKey: "nav.codebaseGraph",
        to: CODEBASE_GRAPH_URL,
        icon: Network,
        roles: ["admin"],
        external: true,
      },
    ],
  },
];
