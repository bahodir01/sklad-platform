import { useT } from "@/shared/i18n/I18nContext";
import { useUpdateMyLanguage } from "@/entities/session/api/mutations";
import { useSessionStore } from "@/entities/session/model/session-store";
import { Button } from "@/shared/ui/button";
import { cn } from "@/shared/lib/utils";
import type { Language } from "@/shared/api/model-types";

const OPTIONS: { value: Language; label: string }[] = [
  { value: "ru", label: "RU" },
  { value: "uz", label: "UZ" },
];

/**
 * Переключатель языка интерфейса (вне спека15). Меняет язык МГНОВЕННО
 * (setLang — локальное состояние), а если пользователь уже авторизован —
 * ещё и сохраняет выбор на сервере (PATCH /auth/me, users.language), чтобы
 * он не терялся при входе с другого устройства. До логина сохраняется
 * только в этом браузере (localStorage, см. I18nContext).
 */
export function LanguageSwitcher() {
  const { lang, setLang } = useT();
  const status = useSessionStore((s) => s.status);
  const updateLanguage = useUpdateMyLanguage();

  const handlePick = (next: Language) => {
    if (next === lang) return;
    setLang(next);
    if (status === "authenticated") {
      updateLanguage.mutate(next);
    }
  };

  return (
    <div className="flex items-center gap-0.5 rounded-md border p-0.5" role="group" aria-label="Язык интерфейса / Til">
      {OPTIONS.map((opt) => (
        <Button
          key={opt.value}
          type="button"
          size="sm"
          variant={opt.value === lang ? "default" : "ghost"}
          className={cn("h-6 px-2 text-xs")}
          onClick={() => handlePick(opt.value)}
          aria-pressed={opt.value === lang}
        >
          {opt.label}
        </Button>
      ))}
    </div>
  );
}
