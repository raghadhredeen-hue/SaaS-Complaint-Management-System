import { Building2, Globe, ImageUp, Mail, UserRound } from "lucide-react";
import { useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { InterfaceLanguage, type TenantCreationRequest } from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import { InfoNotice } from "../../../design-system/InfoNotice";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { SelectInput } from "../../../design-system/SelectInput";
import { TextInput } from "../../../design-system/TextInput";
import { DEFAULT_TIME_ZONE, TimeZoneSelect } from "../../../design-system/TimeZoneSelect";
import {
  TENANT_LOGO_RULES,
  tenantLogoAsInitialData,
  tenantLogoFileProblem,
} from "../../tenant-setup/hooks/useTenantBranding";
import styles from "./TenantAccountForm.module.css";

/**
 * The form only (SRP): a new organization and its first administrator, for the super admin (FR-01). It never calls
 * the API. A note says the organization works at once, its administrator gets a "set your password" link, and it
 * gets the default plan (named when known). Its time zone starts at Damascus.
 */
interface TenantAccountFormProps {
  defaultPlanName?: string;
  isSaving: boolean;
  onSubmit: (values: TenantCreationRequest) => void;
  onCancel: () => void;
}

export function TenantAccountForm({ defaultPlanName, isSaving, onSubmit, onCancel }: TenantAccountFormProps) {
  const { t, i18n } = useTranslation();
  const [displayName, setDisplayName] = useState("");
  const [tenantSlug, setTenantSlug] = useState("");
  const [adminName, setAdminName] = useState("");
  const [adminEmail, setAdminEmail] = useState("");
  const [adminLanguage, setAdminLanguage] = useState<string>(i18n.language.startsWith("ar") ? InterfaceLanguage.AR : InterfaceLanguage.EN);
  const [timeZone, setTimeZone] = useState(DEFAULT_TIME_ZONE);
  const fileInput = useRef<HTMLInputElement>(null);
  const [logoFile, setLogoFile] = useState<File | null>(null);
  const [logoProblem, setLogoProblem] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const initialLogo = logoFile ? await tenantLogoAsInitialData(logoFile) : null;
    onSubmit({
      display_name: displayName,
      tenant_slug: tenantSlug,
      tenant_admin_display_name: adminName,
      tenant_admin_email: adminEmail,
      tenant_admin_preferred_language: adminLanguage as InterfaceLanguage,
      time_zone: timeZone,
      ...(initialLogo ? {
        initial_logo_file_name: initialLogo.fileName,
        initial_logo_content_base64: initialLogo.contentBase64,
      } : {}),
    });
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

  return (
    <form className={pageStyles.form} onSubmit={submit}>
      <div className={pageStyles.formRow}>
        <TextInput label={t("platform.tenantName")} icon={Building2} value={displayName} onChange={setDisplayName} maxLength={fieldLimits.tenantName} required />
        <TextInput
          label={t("platform.tenantSlug")}
          icon={Globe}
          dir="ltr"
          autoComplete="off"
          hint={t("platform.tenantSlugCreateHint")}
          value={tenantSlug}
          onChange={setTenantSlug}
          maxLength={fieldLimits.tenantSlug}
          required
        />
      </div>
      <TimeZoneSelect label={t("timeZone.label")} hint={t("timeZone.createHint")} value={timeZone} onChange={setTimeZone} />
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
        {logoProblem && <p className={pageStyles.statusMessage}>{logoProblem}</p>}
      </div>
      <fieldset className={styles.tenantAdmin}>
        <legend className={styles.legend}>{t("platform.tenantAdmin")}</legend>
        <TextInput label={t("platform.adminName")} icon={UserRound} value={adminName} onChange={setAdminName} maxLength={fieldLimits.employeeDisplayName} required />
        <TextInput label={t("platform.adminEmail")} icon={Mail} type="email" dir="ltr" autoComplete="off" value={adminEmail} onChange={setAdminEmail} maxLength={fieldLimits.email} required />
        <SelectInput
          label={t("platform.adminLanguage")}
          value={adminLanguage}
          onChange={setAdminLanguage}
          options={[
            { value: InterfaceLanguage.AR, label: "العربية" },
            { value: InterfaceLanguage.EN, label: "English" },
          ]}
        />
      </fieldset>
      <InfoNotice
        message={defaultPlanName ? `${t("platform.createNotice")} ${t("platform.defaultPlanNotice", { plan: defaultPlanName })}` : t("platform.createNotice")}
      />
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("platform.cancel")}</Button>
        <Button type="submit" variant="primary" disabled={isSaving}>{t("platform.createSubmit")}</Button>
      </div>
    </form>
  );
}
