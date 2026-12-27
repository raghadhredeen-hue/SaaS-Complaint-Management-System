import { QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { queryClient } from "../api-client/queryClient";
import { ToastProvider } from "../design-system/Toasts";
import { useAccountPreferredLanguage } from "../localization/useAccountPreferredLanguage";
import { useDocumentDirection } from "../localization/useDocumentDirection";
import { useAuthenticatedAccountConfirmation } from "../authentication/hooks/useAuthenticatedAccountConfirmation";

function AuthenticationAndDirection({ children }: { children: ReactNode }) {
  useDocumentDirection();
  useAuthenticatedAccountConfirmation();
  useAccountPreferredLanguage();
  return <>{children}</>;
}

export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthenticationAndDirection>
        <ToastProvider>{children}</ToastProvider>
      </AuthenticationAndDirection>
    </QueryClientProvider>
  );
}
