import { Building2, CircleCheck, Globe, ImageUp, LockKeyhole, LogIn, Mail, UserRound } from "lucide-react";
import { useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";

import { apiErrorCode, apiErrorDetails } from "../../api-client/apiErrorCode";
import { InterfaceLanguage, type TenantRegistrationResponse } from "../../api-client/generated";
import { fieldLimits } from "../../api-client/schemaLimits";
import { Button } from "../../design-system/Button";
import { ErrorNotice } from "../../design-system/ErrorNotice";
import { SelectInput } from "../../design-system/SelectInput";
import { TextInput } from "../../design-system/TextInput";
import { DEFAULT_TIME_ZONE, TimeZoneSelect } from "../../design-system/TimeZoneSelect";
import { AuthenticationCard } from "../components/AuthenticationCard";
import styles from "../components/AuthenticationCard.module.css";
import { useTenantRegistration } from "../hooks/useTenantRegistration";
import { refusalMessage } from "../tenantRefusalMessage";
import {
  TENANT_LOGO_RULES,
  tenantLogoAsInitialData,
  tenantLogoFileProblem,
} from "../../features/tenant-setup/hooks/useTenantBranding";

// Keeps a left-to-right address whole inside an Arabic sentence (Unicode isolates, no markup needed).
const leftToRight = (text: string) => `⁦${text}⁩`;

/**
 * `/register-organization` (FR-01): any organization registers itself, its time zone and its administrator (name,
 * email, password, language). The address is its subdomain and its login name, and never changes. The organization waits for the
 * platform team's approval: the page then says so, and the administrator is emailed once it is approved.
 */
export function TenantRegistrationPage() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const registration = useTenantRegistration();
  const [displayName, setDisplayName] = useState("");
  const [tenantSlug, setTenantSlug] = useState("");
  const [adminName, setAdminName] = useState("");
  const [adminEmail, setAdminEmail] = useState("");
  const [password, setPassword] = useState("");
  const [language, setLanguage] = useState<string>(i18n.language.startsWith("ar") ? InterfaceLanguage.AR : InterfaceLanguage.EN);
  const [timeZone, setTimeZone] = useState(DEFAULT_TIME_ZONE);
  const [received, setReceived] = useState<TenantRegistrationResponse | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [logoProblem, setLogoProblem] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const passwordMinimum = fieldLimits.passwordMinimum ?? 8;
  const registrationErrorCode = registration.error ? apiErrorCode(registration.error) : null;
  const clearFieldError = (name: string) => setFieldErrors((current) => {
    if (!current[name]) return current;
    const next = { ...current };
    delete next[name];
    return next;
  });

  async function submit(event: FormEvent) {
    event.preventDefault();
    const form = event.currentTarget;
    if (received) {
      navigate(`/login/${encodeURIComponent(received.tenant_slug)}/admin`); // the person who registered is its tenant admin
      return;
    }
    const nextErrors: Record<string, string> = {};
    if (!displayName.trim()) nextErrors.displayName = t("validation.required");
    if (!tenantSlug.trim()) nextErrors.tenantSlug = t("validation.required");
    else if (!/^[a-z][a-z0-9-]{1,38}[a-z0-9]$/.test(tenantSlug.trim().toLowerCase())) nextErrors.tenantSlug = t("validation.tenantSlug");
    if (!adminName.trim()) nextErrors.adminName = t("validation.required");
    if (!adminEmail.trim()) nextErrors.adminEmail = t("validation.required");
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(adminEmail.trim())) nextErrors.adminEmail = t("validation.email");
    if (!password) nextErrors.password = t("validation.required");
    else if (password.length < passwordMinimum) nextErrors.password = t("validation.passwordMinimum", { count: passwordMinimum });
    setFieldErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      requestAnimationFrame(() => {
        const invalid = form.querySelector<HTMLElement>('[aria-invalid="true"]');
        invalid?.focus();
      });
      return;
    }
    const initialLogo = logoFile ? await tenantLogoAsInitialData(logoFile) : null;
    registration.mutate(
      {
        display_name: displayName,
        tenant_slug: tenantSlug,
        tenant_admin_display_name: adminName,
        tenant_admin_email: adminEmail,
        password,
        tenant_admin_preferred_language: language as InterfaceLanguage,
        time_zone: timeZone,
        ...(initialLogo ? {
          initial_logo_file_name: initialLogo.fileName,
          initial_logo_content_base64: initialLogo.contentBase64,
        } : {}),
      },
      { onSuccess: setReceived },
    );
  }

  function chooseLogo(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    const problem = tenantLogoFileProblem(file);
    if (problem) {
      setLogoProblem(t(`tenantBranding.logoProblem.${problem}`, { size: "1 MB" }));
      return;
    }
    setLogoProblem(null);
    setLogoFile(file);
  }

  if (received) {
    return (
      <AuthenticationCard title={t("tenantRegistration.receivedTitle")} intro="" onSubmit={submit}>
        <div className={styles.received}>
          <CircleCheck className={styles.receivedIcon} aria-hidden="true" />
          <p>{t("tenantRegistration.received", { name: received.display_name, slug: leftToRight(received.tenant_slug) })}</p>
        </div>
        <Button type="submit" variant="primary" icon={LogIn} className={styles.submit}>{t("tenantRegistration.backToLogin")}</Button>
      </AuthenticationCard>
    );
  }

  return (
    <AuthenticationCard title={t("tenantRegistration.title")} intro={t("tenantRegistration.intro")} onSubmit={submit}>
      {registration.error && <ErrorNotice message={refusalMessage(t, apiErrorCode(registration.error), apiErrorDetails(registration.error))} />}
      <TextInput
        label={t("tenantRegistration.organizationName")}
        icon={Building2}
        value={displayName}
        onChange={(value) => { setDisplayName(value); clearFieldError("displayName"); }}
        error={fieldErrors.displayName}
        maxLength={fieldLimits.tenantName}
        required
      />
      <TextInput
        label={t("tenantRegistration.tenantSlug")}
        icon={Globe}
        dir="ltr"
        autoComplete="off"
        hint={t("tenantRegistration.tenantSlugHint")}
        value={tenantSlug}
        onChange={(value) => { setTenantSlug(value); clearFieldError("tenantSlug"); }}
        error={fieldErrors.tenantSlug ?? (
          registrationErrorCode === "tenant_slug_taken" || registrationErrorCode === "tenant_slug_invalid"
            ? t(`apiErrors.${registrationErrorCode}`)
            : undefined
        )}
        maxLength={fieldLimits.tenantSlug}
        required
      />
      <TimeZoneSelect label={t("timeZone.label")} hint={t("timeZone.registrationHint")} value={timeZone} onChange={setTimeZone} />
      <div>
        <input
          ref={fileInput}
          type="file"
          accept={TENANT_LOGO_RULES.accept}
          onChange={chooseLogo}
          hidden
        />
        <Button type="button" variant="secondary" icon={ImageUp} onClick={() => fileInput.current?.click()}>
          {logoFile ? logoFile.name : t("tenantBranding.chooseLogo")}
        </Button>
        {logoProblem && <p className={styles.switchLine}>{logoProblem}</p>}
      </div>
      <TextInput
        label={t("tenantRegistration.adminName")}
        icon={UserRound}
        autoComplete="name"
        value={adminName}
        onChange={(value) => { setAdminName(value); clearFieldError("adminName"); }}
        error={fieldErrors.adminName}
        maxLength={fieldLimits.employeeDisplayName}
        required
      />
      <TextInput
        label={t("tenantRegistration.adminEmail")}
        type="email"
        icon={Mail}
        dir="ltr"
        autoComplete="email"
        hint={t("tenantRegistration.adminEmailHint")}
        value={adminEmail}
        onChange={(value) => { setAdminEmail(value); clearFieldError("adminEmail"); }}
        error={fieldErrors.adminEmail ?? (
          registrationErrorCode === "email_address_invalid" || registrationErrorCode === "email_already_registered"
            ? t(`apiErrors.${registrationErrorCode}`)
            : undefined
        )}
        maxLength={fieldLimits.email}
        required
      />
      <TextInput
        label={t("login.password")}
        type="password"
        icon={LockKeyhole}
        autoComplete="new-password"
        hint={t("profile.passwordHint", { count: passwordMinimum })}
        minLength={passwordMinimum}
        value={password}
        onChange={(value) => { setPassword(value); clearFieldError("password"); }}
        error={fieldErrors.password}
        required
      />
      <SelectInput
        label={t("tenantRegistration.language")}
        value={language}
        onChange={setLanguage}
        options={[
          { value: InterfaceLanguage.AR, label: "العربية" },
          { value: InterfaceLanguage.EN, label: "English" },
        ]}
      />
      <Button type="submit" variant="primary" icon={Building2} className={styles.submit} disabled={registration.isPending}>
        {t("tenantRegistration.submit")}
      </Button>
      <p className={styles.switchLine}>
        {t("tenantRegistration.haveAccount")}{" "}
        <Link to="/login" className={styles.textLink}>{t("login.title")}</Link>
      </p>
    </AuthenticationCard>
  );
}
