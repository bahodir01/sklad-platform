import { Navigate } from "react-router-dom";
import { useSessionStore } from "@/entities/session/model/session-store";
import { LoginForm } from "@/features/auth/login-form/LoginForm";
import { LanguageSwitcher } from "@/features/session/language-switcher/LanguageSwitcher";
import { Card, CardContent } from "@/shared/ui/card";
import { HOME_ROUTE } from "@/shared/config/routes";

/**
 * Экран входа (§6). Аутентифицированного редиректит на точку входа —
 * логин не показываем повторно. Переключатель языка — здесь тоже (вне
 * спека15): до входа язык ещё не знает сервер, выбор живёт в localStorage.
 */
export function LoginPage() {
  const status = useSessionStore((s) => s.status);
  if (status === "authenticated") {
    return <Navigate to={HOME_ROUTE} replace />;
  }
  return (
    <Card>
      <CardContent className="pt-6">
        <div className="mb-4 flex justify-end">
          <LanguageSwitcher />
        </div>
        <LoginForm />
      </CardContent>
    </Card>
  );
}
