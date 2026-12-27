import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useParams } from "react-router-dom";

import { apiErrorCode, apiErrorDetails } from "../../api-client/apiErrorCode";
import { InterfaceLanguage } from "../../api-client/generated";
import { fieldLimits } from "../../api-client/schemaLimits";
import { Button } from "../../design-system/Button";
import { ErrorNotice } from "../../design-system/ErrorNotice";
import { TextInput } from "../../design-system/TextInput";
import { localizedOrganizationName, usePublicTenantBranding } from "../../tenant-branding/usePublicTenantBranding";
import { TenantAuthenticationShell } from "../components/TenantAuthenticationShell";
import styles from "../components/TenantAuthenticationShell.module.css";
import { useCanonicalTenantSlug } from "../hooks/useCanonicalTenantSlug";
import { useCustomerRegistration } from "../hooks/useCustomerRegistration";
import { loginPageAddress } from "../loginPortals";
import { useStoredAuthentication } from "../useStoredAuthentication";
import { refusalMessage } from "../tenantRefusalMessage";

/**
 * `/login/{tenant}/register` (FR-38): a customer creates their own account in the organization of the link. The account works at once: no email confirmation; the server emails the
 * address that the account was created. The interface language at that moment becomes the account's language.
 */
export function CustomerRegistrationPage() {
  const { t, i18n } = useTranslation();
  const { tenantSlug: slugInAddress = "" } = useParams();
  const canonical = useCanonicalTenantSlug(slugInAddress);
  const tenantSlug = canonical.tenantSlug;
  const authentication = useStoredAuthentication();
  const registration = useCustomerRegistration();
  const organizationName = localizedOrganizationName(usePublicTenantBranding(tenantSlug).data, i18n.language);
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [password, setPassword] = useState("");
  const [repeatedPassword, setRepeatedPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const passwordMinimum = fieldLimits.passwordMinimum ?? 8;
  const registrationErrorCode = registration.error ? apiErrorCode(registration.error) : null;
  const clearFieldError = (name: string) => setFieldErrors((current) => {
    if (!current[name]) return current;
    const next = { ...current };
    delete next[name];
    return next;
  });

  if (canonical.redirect) return <Navigate to={canonical.redirect} replace />;
  if (authentication) return <Navigate to="/" replace />;

  function submit(event: FormEvent) {
    event.preventDefault();
    const form = event.currentTarget;
    const nextErrors: Record<string, string> = {};
    if (!displayName.trim()) nextErrors.displayName = t("validation.required");
    if (!email.trim()) nextErrors.email = t("validation.required");
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) nextErrors.email = t("validation.email");
    if (phoneNumber && !/^[0-9][0-9\s-]{4}[0-9\s-]*$/.test(phoneNumber) || phoneNumber && phoneNumber.replace(/\D/g, "").length < 6) {
      nextErrors.phoneNumber = t("validation.phone");
    }
    if (!password) nextErrors.password = t("validation.required");
    else if (password.length < passwordMinimum) nextErrors.password = t("validation.passwordMinimum", { count: passwordMinimum });
    if (!repeatedPassword) nextErrors.repeatedPassword = t("validation.required");
    else if (password !== repeatedPassword) nextErrors.repeatedPassword = t("validation.passwordsDiffer");
    setFieldErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      requestAnimationFrame(() => {
        const invalid = form.querySelector<HTMLElement>('[aria-invalid="true"]');
        invalid?.focus();
      });
      return;
    }
    registration.mutate({
      tenantSlug,
      form: {
        display_name: displayName,
        email,
        phone_number: phoneNumber,
        password,
        preferred_language: i18n.language.startsWith("ar") ? InterfaceLanguage.AR : InterfaceLanguage.EN,
      },
    });
  }

  return (
    <TenantAuthenticationShell
      tenantSlug={tenantSlug}
      title={t("registration.customerTitle")}
      intro={organizationName ? t("registration.introWithOrganization", { organization: organizationName }) : t("registration.intro")}
      onSubmit={submit}
    >
      {registration.error && <ErrorNotice message={refusalMessage(t, apiErrorCode(registration.error), apiErrorDetails(registration.error))} />}
      <TextInput
        label={t("registration.displayName")}
        placeholder={t("registration.displayNamePlaceholder")}
        autoComplete="name"
        value={displayName}
        onChange={(value) => { setDisplayName(value); clearFieldError("displayName"); }}
        error={fieldErrors.displayName}
        required
      />
      <TextInput
        label={t("login.email")}
        type="email"
        placeholder={t("login.emailPlaceholder")}
        autoComplete="email"
        value={email}
        onChange={(value) => { setEmail(value); clearFieldError("email"); }}
        error={fieldErrors.email ?? (
          registrationErrorCode === "email_already_registered" || registrationErrorCode === "email_address_invalid"
            ? t(`apiErrors.${registrationErrorCode}`)
            : undefined
        )}
        required
      />
      <TextInput
        label={t("profile.phoneNumber")}
        optional
        dir="ltr"
        placeholder={t("profile.phoneNumberPlaceholder")}
        inputMode="tel"
        autoComplete="tel"
        value={phoneNumber}
        onChange={(value) => { setPhoneNumber(value); clearFieldError("phoneNumber"); }}
        error={fieldErrors.phoneNumber}
      />
      <TextInput
        label={t("login.password")}
        type="password"
        revealAsText
        autoComplete="new-password"
        hint={t("profile.passwordHint", { count: passwordMinimum })}
        minLength={passwordMinimum}
        value={password}
        onChange={(value) => { setPassword(value); clearFieldError("password"); }}
        error={fieldErrors.password}
        required
      />
      <TextInput
        label={t("registration.repeatPassword")}
        type="password"
        revealAsText
        autoComplete="new-password"
        value={repeatedPassword}
        onChange={(value) => { setRepeatedPassword(value); clearFieldError("repeatedPassword"); }}
        error={fieldErrors.repeatedPassword}
        required
      />
      <Button type="submit" variant="primary" className={styles.submit} disabled={registration.isPending}>
        {t("registration.submit")}
      </Button>
      <p className={styles.switchLine}>
        {t("registration.haveAccount")}{" "}
        <Link to={loginPageAddress(tenantSlug)} className={styles.textLink}>{t("login.title")}</Link>
      </p>
    </TenantAuthenticationShell>
  );
}
