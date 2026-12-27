import { LockKeyhole, LogIn, Mail } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Navigate } from "react-router-dom";

import { apiErrorCode, apiErrorDetails } from "../../../api-client/apiErrorCode";
import { AuthenticationCard } from "../../../authentication/components/AuthenticationCard";
import styles from "../../../authentication/components/AuthenticationCard.module.css";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { TextInput } from "../../../design-system/TextInput";
import { usePlatformLogin, usePlatformSetupStatus } from "../hooks/usePlatformAuthentication";
import { usePlatformSession } from "../platformSessionStore";
import { refusalMessage } from "../../../authentication/tenantRefusalMessage";

/** `/platform/login` (FR-01): the super admin's login, without an organization. Before the first super admin exists it leads to the setup page. */
export function PlatformLoginPage() {
  const { t } = useTranslation();
  const session = usePlatformSession();
  const status = usePlatformSetupStatus();
  const login = usePlatformLogin();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  if (session) return <Navigate to="/platform/tenants" replace />; // Sprint 1: the dashboard returns with Sprint 2
  if (status.data?.is_open) return <Navigate to="/platform/setup" replace />;

  function submit(event: FormEvent) {
    event.preventDefault();
    login.mutate({ email, password });
  }

  return (
    <AuthenticationCard title={t("platform.loginTitle")} intro={t("platform.loginIntro")} onSubmit={submit}>
      {login.error && <ErrorNotice message={refusalMessage(t, apiErrorCode(login.error), apiErrorDetails(login.error))} />}
      <TextInput
        label={t("login.email")}
        type="email"
        icon={Mail}
        placeholder={t("login.emailPlaceholder")}
        autoComplete="username"
        value={email}
        onChange={setEmail}
        required
      />
      <TextInput
        label={t("login.password")}
        type="password"
        icon={LockKeyhole}
        autoComplete="current-password"
        value={password}
        onChange={setPassword}
        required
      />
      <Button type="submit" variant="primary" icon={LogIn} className={styles.submit} disabled={login.isPending}>
        {t("login.submit")}
      </Button>
    </AuthenticationCard>
  );
}
