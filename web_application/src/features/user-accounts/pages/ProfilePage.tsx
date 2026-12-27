import { BriefcaseBusiness, KeyRound, LockKeyhole, Mail, Phone, Save, ShieldCheck, UserRound } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import { AccountType, InterfaceLanguage, type AuthenticatedAccountResponse } from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { useStoredAuthentication } from "../../../authentication/useStoredAuthentication";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { IconSize } from "../../../design-system/iconSize";
import { InfoNotice } from "../../../design-system/InfoNotice";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { SelectInput } from "../../../design-system/SelectInput";
import { TextInput } from "../../../design-system/TextInput";
import { useToast } from "../../../design-system/Toasts";
import { useDomainEnumLabels } from "../../../localization/domainEnumLabels";
import { useSignedInOrganizationName } from "../../../tenant-branding/usePublicTenantBranding";
import { useChangeOwnPassword, useReviseOwnProfile } from "../hooks/useOwnProfile";
import styles from "./ProfilePage.module.css";

const ACCOUNT_TYPE_ICON = {
  [AccountType.TENANT_ADMIN]: ShieldCheck,
  [AccountType.TENANT_EMPLOYEE]: BriefcaseBusiness,
  [AccountType.CUSTOMER]: UserRound,
} as const;

/**
 * "My profile" of every account (FR-26, FR-27): `/workspace/profile` for staff, `/my-profile` for customers.
 * The name, phone number and preferred language are saved together; the email is the login name and stays.
 * Changing the password needs the current one, and logs the account out of its other devices.
 */
export function ProfilePage() {
  const { t } = useTranslation();
  const account = useStoredAuthentication()?.account;
  const organizationName = useSignedInOrganizationName();
  if (!account) return null;
  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("profile.title")}</h1>
          <p className={pageStyles.intro}>{t("profile.intro", { organization: organizationName })}</p>
        </div>
      </header>
      <div className={styles.panels}>
        <PersonalInformationPanel account={account} />
        <PasswordChangePanel />
      </div>
    </section>
  );
}

function PersonalInformationPanel({ account }: { account: AuthenticatedAccountResponse }) {
  const { t, i18n } = useTranslation();
  const enumLabel = useDomainEnumLabels();
  const showToast = useToast();
  const revise = useReviseOwnProfile();
  const [displayName, setDisplayName] = useState(account.display_name);
  const [phoneNumber, setPhoneNumber] = useState(account.phone_number ?? "");
  const [preferredLanguage, setPreferredLanguage] = useState<string>(account.preferred_language);
  const AccountTypeIcon = ACCOUNT_TYPE_ICON[account.account_type];

  // The language can also change from the account menu while this page is open.
  useEffect(() => setPreferredLanguage(account.preferred_language), [account.preferred_language]);

  function submit(event: FormEvent) {
    event.preventDefault();
    revise.mutate(
      { display_name: displayName, phone_number: phoneNumber, preferred_language: preferredLanguage as InterfaceLanguage },
      {
        onSuccess: (saved) => {
          setDisplayName(saved.display_name);
          setPhoneNumber(saved.phone_number ?? "");
          showToast(i18n.getFixedT(saved.preferred_language)("profile.saved")); // in the language just chosen
        },
      },
    );
  }

  return (
    <form className={`${pageStyles.card} ${styles.panel}`} onSubmit={submit}>
      <h2 className={styles.panelTitle}>
        <UserRound size={IconSize.medium} aria-hidden="true" />
        {t("profile.personalInformation")}
      </h2>
      {revise.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(revise.error)}`)} />}
      <TextInput label={t("profile.displayName")} icon={UserRound} autoComplete="name" value={displayName} onChange={setDisplayName} required />
      <TextInput
        label={t("login.email")}
        type="email"
        icon={Mail}
        dir="ltr"
        hint={t("profile.emailHint")}
        value={account.email}
        onChange={() => undefined}
        readOnly
      />
      <TextInput
        label={t("profile.phoneNumber")}
        optional
        icon={Phone}
        dir="ltr"
        placeholder={t("profile.phoneNumberPlaceholder")}
        inputMode="tel"
        autoComplete="tel"
        value={phoneNumber}
        onChange={setPhoneNumber}
      />
      <SelectInput
        label={t("profile.preferredLanguage")}
        hint={t("profile.preferredLanguageHint")}
        value={preferredLanguage}
        onChange={setPreferredLanguage}
        options={[
          { value: InterfaceLanguage.AR, label: "العربية" },
          { value: InterfaceLanguage.EN, label: "English" },
        ]}
      />
      <div className={styles.accountType}>
        <span className={styles.accountTypeLabel}>{t("profile.accountType")}</span>
        <span className={styles.accountTypePill}>
          <AccountTypeIcon size={IconSize.small} aria-hidden="true" />
          {enumLabel("account_type", account.account_type)}
        </span>
      </div>
      <div className={styles.panelActions}>
        <Button type="submit" variant="primary" icon={Save} disabled={revise.isPending}>{t("profile.save")}</Button>
      </div>
    </form>
  );
}

function PasswordChangePanel() {
  const { t } = useTranslation();
  const showToast = useToast();
  const changePassword = useChangeOwnPassword();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [repeatedPassword, setRepeatedPassword] = useState("");
  const [passwordsDiffer, setPasswordsDiffer] = useState(false);

  function submit(event: FormEvent) {
    event.preventDefault();
    const differ = newPassword !== repeatedPassword;
    setPasswordsDiffer(differ);
    if (differ) return;
    changePassword.mutate(
      { current_password: currentPassword, new_password: newPassword },
      {
        onSuccess: () => {
          setCurrentPassword("");
          setNewPassword("");
          setRepeatedPassword("");
          showToast(t("profile.passwordChanged"));
        },
      },
    );
  }

  return (
    <form className={`${pageStyles.card} ${styles.panel}`} onSubmit={submit}>
      <h2 className={styles.panelTitle}>
        <KeyRound size={IconSize.medium} aria-hidden="true" />
        {t("profile.changePassword")}
      </h2>
      {changePassword.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(changePassword.error)}`)} />}
      {passwordsDiffer && <ErrorNotice message={t("passwordReset.passwordsDiffer")} />}
      <TextInput
        label={t("profile.currentPassword")}
        type="password"
        icon={LockKeyhole}
        autoComplete="current-password"
        value={currentPassword}
        onChange={setCurrentPassword}
        required
      />
      <TextInput
        label={t("passwordReset.newPassword")}
        type="password"
        icon={LockKeyhole}
        autoComplete="new-password"
        hint={t("profile.passwordHint", { count: fieldLimits.passwordMinimum })}
        minLength={fieldLimits.passwordMinimum}
        value={newPassword}
        onChange={setNewPassword}
        required
      />
      <TextInput
        label={t("passwordReset.repeatNewPassword")}
        type="password"
        icon={LockKeyhole}
        autoComplete="new-password"
        value={repeatedPassword}
        onChange={setRepeatedPassword}
        required
      />
      <InfoNotice message={t("profile.otherDevicesLoggedOut")} />
      <div className={styles.panelActions}>
        <Button type="submit" variant="primary" icon={KeyRound} disabled={changePassword.isPending}>
          {t("profile.changePassword")}
        </Button>
      </div>
    </form>
  );
}
