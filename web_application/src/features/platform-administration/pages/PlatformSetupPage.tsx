import { LockKeyhole, LogIn, Mail, ShieldCheck, UserRound } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, useNavigate } from "react-router-dom";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { AuthenticationCard } from "../../../authentication/components/AuthenticationCard";
import styles from "../../../authentication/components/AuthenticationCard.module.css";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { InfoNotice } from "../../../design-system/InfoNotice";
import { TextInput } from "../../../design-system/TextInput";
import { usePlatformSetupStatus, useSetUpPlatform } from "../hooks/usePlatformAuthentication";
import { usePlatformSession } from "../platformSessionStore";

/**
 * `/platform/setup` (FR-01): the platform owner creates the first super admin account and is logged in at once.
 * The page works while the platform has no super admin; after that it says so and leads to the platform login.
 */
export function PlatformSetupPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const session = usePlatformSession();
  const status = usePlatformSetupStatus();
  const setup = useSetUpPlatform();
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  if (session) return <Navigate to="/platform/tenants" replace />; // Sprint 1: the dashboard returns with Sprint 2
  const isClosed = status.data?.is_open === false;

  function submit(event: FormEvent) {
    event.preventDefault();
    if (isClosed) navigate("/platform/login");
    else setup.mutate({ display_name: displayName, email, password });
  }

  return (
    <AuthenticationCard title={t("platform.setupTitle")} intro={isClosed ? "" : t("platform.setupIntro")} onSubmit={submit}>
      {isClosed ? (
        <>
          <InfoNotice message={t("platform.setupClosed")} />
          <Button type="submit" variant="primary" icon={LogIn} className={styles.submit}>{t("platform.goToLogin")}</Button>
        </>
      ) : (
        <>
          {setup.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(setup.error)}`)} />}
          <TextInput label={t("platform.displayName")} icon={UserRound} autoComplete="name" value={displayName} onChange={setDisplayName} required />
          <TextInput
            label={t("login.email")}
            type="email"
            icon={Mail}
            dir="ltr"
            autoComplete="username"
            value={email}
            onChange={setEmail}
            required
          />
          <TextInput
            label={t("login.password")}
            type="password"
            icon={LockKeyhole}
            autoComplete="new-password"
            hint={t("profile.passwordHint", { count: fieldLimits.passwordMinimum })}
            minLength={fieldLimits.passwordMinimum}
            value={password}
            onChange={setPassword}
            required
          />
          <Button type="submit" variant="primary" icon={ShieldCheck} className={styles.submit} disabled={setup.isPending || status.isPending}>
            {t("platform.setupSubmit")}
          </Button>
        </>
      )}
    </AuthenticationCard>
  );
}
