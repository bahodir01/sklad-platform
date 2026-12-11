import type { components } from "@/shared/api/schema";

/** GET /support-messages — журнал обращений IT-поддержки бота (вне спека15). */
export type SupportMessage = components["schemas"]["SupportMessageRead"];
