/**
 * Рассылка в Telegram-группы: всё, что пишут боту в личку, он сам
 * копирует в свои группы. Данные живут в автономном сервисе notifier/
 * (не в БД платформы); api проксирует /admin/group-notifier/* к нему.
 */

export interface NotifierBot {
  id: string;
  name: string;
  username: string;
  /** Токен целиком сервер не отдаёт никогда — только маска. */
  token_masked: string;
  /** Кто может писать боту для пересылки в группы. Пусто — любой. */
  allowed_user_ids: number[];
  /** Типы проблем: бот спрашивает тип, в группу уходит хэштегом. Пусто — не спрашивает. */
  categories: NotifierCategory[];
  /** Состояние фоновой пересылки (polling) этого бота. */
  status: "starting" | "running" | "error" | "stopped";
  last_error: string | null;
}

export interface NotifierCategory {
  id: string;
  name: string;
}

export interface NotifierGroup {
  id: string;
  title: string;
  chat_id: number;
  bot_id: string;
}

export interface DiscoveredChat {
  chat_id: number;
  title: string;
  type: string;
  already_added: boolean;
}
