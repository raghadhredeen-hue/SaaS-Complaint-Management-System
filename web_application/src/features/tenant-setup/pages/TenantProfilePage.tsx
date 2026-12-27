import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import type { TenantProfileResponse, TenantProfileRevisionRequest } from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";
import { TimeZoneSelect } from "../../../design-system/TimeZoneSelect";
import { useToast } from "../../../design-system/Toasts";
import { useDateFormatting } from "../../../localization/useDateFormatting";
import { useReviseTenantProfile, useTenantProfile } from "../hooks/useTenantProfile";

// The same limits as Core Service (`tenant_profile.py`); the server checks them again.
const MAXIMUM_LENGTH = { name: 120, contactEmail: 320, contactPhoneNumber: 30, postalAddress: 300, workingHours: 200 } as const;

type ProfileForm = Required<{ [Field in keyof TenantProfileRevisionRequest]: string }>;

function formOf(profile: TenantProfileResponse): ProfileForm {
  return {
    organization_name_ar: profile.organization_name_ar ?? "",
    organization_name_en: profile.organization_name_en ?? "",
    contact_email: profile.contact_email ?? "",
    contact_phone_number: profile.contact_phone_number ?? "",
    postal_address: profile.postal_address ?? "",
    working_hours: profile.working_hours ?? "",
    time_zone: profile.time_zone,
  };
}

/**
 * `/workspace/settings/profile` (Tenant Admin, FR-08): the organization's information.
 * The tenant admin never submits a complaint; saving this form is their event (`TenantProfileRevised`).
 * Its time zone (step 7b) sets where the plan month starts and the zone the organization's pages show times in.
 */
export function TenantProfilePage() {
  const { t } = useTranslation();
  const { formatDateTime } = useDateFormatting();
  const profile = useTenantProfile();
  const revise = useReviseTenantProfile();
  const showToast = useToast();
  const [form, setForm] = useState<ProfileForm | null>(null);

  useEffect(() => {
    if (profile.data) setForm(formOf(profile.data));
  }, [profile.data]);

  if (profile.isPending || !form) return <LoadingSkeleton shape="form" rows={3} />;

  const set = (field: keyof ProfileForm) => (value: string) => setForm({ ...form, [field]: value });

  function submit(event: FormEvent) {
    event.preventDefault();
    if (form) revise.mutate(form, { onSuccess: () => showToast(t("tenantProfile.saved")) });
  }

  const revisedAt = profile.data?.revised_at;

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("tenantProfile.title")}</h1>
          <p className={pageStyles.intro}>{t("tenantProfile.intro")}</p>
        </div>
      </header>
      {revise.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(revise.error)}`)} />}
      <form className={`${pageStyles.card} ${pageStyles.form}`} onSubmit={submit}>
        <div className={pageStyles.formRow}>
          <TextInput label={t("tenantProfile.nameAr")} value={form.organization_name_ar} onChange={set("organization_name_ar")} maxLength={MAXIMUM_LENGTH.name} required />
          <TextInput label={t("tenantProfile.nameEn")} value={form.organization_name_en} onChange={set("organization_name_en")} maxLength={MAXIMUM_LENGTH.name} required />
        </div>
        <div className={pageStyles.formRow}>
          <TextInput
            label={t("tenantProfile.contactEmail")}
            type="email"
            value={form.contact_email}
            onChange={set("contact_email")}
            maxLength={MAXIMUM_LENGTH.contactEmail}
            autoComplete="email"
            dir="ltr"
          />
          <TextInput
            label={t("tenantProfile.contactPhoneNumber")}
            hint={t("tenantProfile.contactPhoneNumberHint")}
            value={form.contact_phone_number}
            onChange={set("contact_phone_number")}
            maxLength={MAXIMUM_LENGTH.contactPhoneNumber}
            inputMode="tel"
            autoComplete="tel"
            dir="ltr"
          />
        </div>
        <TextInput label={t("tenantProfile.postalAddress")} value={form.postal_address} onChange={set("postal_address")} maxLength={MAXIMUM_LENGTH.postalAddress} />
        <TextInput
          label={t("tenantProfile.workingHours")}
          hint={t("tenantProfile.workingHoursHint")}
          value={form.working_hours}
          onChange={set("working_hours")}
          maxLength={MAXIMUM_LENGTH.workingHours}
        />
        <TimeZoneSelect label={t("timeZone.label")} hint={t("timeZone.profileHint")} value={form.time_zone} onChange={set("time_zone")} />
        <p className={pageStyles.intro}>
          {revisedAt ? t("tenantProfile.revisedAt", { time: formatDateTime(revisedAt) }) : t("tenantProfile.neverRevised")}
        </p>
        <div className={pageStyles.formActions}>
          <Button type="submit" variant="primary" disabled={revise.isPending}>{t("tenantProfile.save")}</Button>
        </div>
      </form>
    </section>
  );
}
