import type { ReactNode } from "react";
import { Toaster } from "@/shared/ui/sonner";
import { I18nProvider } from "@/shared/i18n/I18nContext";
import { QueryProvider } from "./QueryProvider";
import { AuthBootstrap } from "./AuthBootstrap";
import { ThemeProvider } from "./ThemeProvider";

/**
 * Композиция провайдеров (§9.1). Toaster — вне роутера, переживает навигацию.
 * ThemeProvider снаружи, чтобы тема применялась и к лоадеру AuthBootstrap.
 * I18nProvider — внутри AuthBootstrap (нужен QueryClient для useMe()), сам
 * работает и до авторизации (тогда язык — из localStorage, см. I18nContext).
 */
export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <ThemeProvider>
      <QueryProvider>
        <AuthBootstrap>
          <I18nProvider>{children}</I18nProvider>
        </AuthBootstrap>
        <Toaster />
      </QueryProvider>
    </ThemeProvider>
  );
}
