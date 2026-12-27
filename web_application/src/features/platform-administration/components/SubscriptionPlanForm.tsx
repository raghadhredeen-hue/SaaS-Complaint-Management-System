import { useId, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import type { SubscriptionPlanDefinitionRequest, SubscriptionPlanResponse } from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import { InfoNotice } from "../../../design-system/InfoNotice";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";
import fieldStyles from "../../../design-system/TextInput.module.css";
import styles from "./SubscriptionPlanForm.module.css";

/** A limit while it is typed: its digits, or "no limit" (which disables the number). */
interface LimitDraft {
  digits: string;
  isUnlimited: boolean;
}

function draftOf(maximum: number | null | undefined, fallback: number): LimitDraft {
  return maximum === null ? { digits: "", isUnlimited: true } : { digits: String(maximum ?? fallback), isUnlimited: false };
}

function limitOf(draft: LimitDraft): number | null {
  return draft.isUnlimited ? null : Number(draft.digits);
}

/** One limit: a whole number from 1, or the "No limit" box beside it. */
function PlanLimitField({ label, hint, draft, onChange }: {
  label: string;
  hint: string;
  draft: LimitDraft;
  onChange: (draft: LimitDraft) => void;
}) {
  const { t } = useTranslation();
  const id = useId();
  return (
    <div className={fieldStyles.field}>
      <label htmlFor={id} className={fieldStyles.label}>{label}</label>
      <div className={styles.limitRow}>
        <input
          id={id}
          type="number"
          inputMode="numeric"
          dir="ltr"
          min={1}
          max={fieldLimits.planLimitMaximum}
          step={1}
          className={`${fieldStyles.control} ${styles.limitNumber}`}
          value={draft.isUnlimited ? "" : draft.digits}
          disabled={draft.isUnlimited}
          required={!draft.isUnlimited}
          aria-describedby={`${id}-hint`}
          onChange={(event) => onChange({ ...draft, digits: event.target.value })}
        />
        <label className={styles.unlimitedChoice}>
          <input
            type="checkbox"
            className={styles.checkbox}
            checked={draft.isUnlimited}
            onChange={(event) => onChange({ ...draft, isUnlimited: event.target.checked })}
          />
          {t("subscriptionPlans.unlimited")}
        </label>
      </div>
      <span id={`${id}-hint`} className={fieldStyles.hint}>{hint}</span>
    </div>
  );
}

/**
 * The form only (SRP): a plan's names and its two limits (FR-02), each a number or "No limit". It never calls the API.
 * A new plan starts from the limits of the platform's first plan (10 employees, 500 complaints a month).
 */
export function SubscriptionPlanForm({ initialPlan, isSaving, onSubmit, onCancel }: {
  initialPlan?: SubscriptionPlanResponse;
  isSaving: boolean;
  onSubmit: (values: SubscriptionPlanDefinitionRequest) => void;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [nameAr, setNameAr] = useState(initialPlan?.name_ar ?? "");
  const [nameEn, setNameEn] = useState(initialPlan?.name_en ?? "");
  const [employees, setEmployees] = useState(draftOf(initialPlan?.max_active_employee_accounts, 10));
  const [complaints, setComplaints] = useState(draftOf(initialPlan?.max_complaints_per_month, 500));

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit({
      name_ar: nameAr,
      name_en: nameEn,
      max_active_employee_accounts: limitOf(employees),
      max_complaints_per_month: limitOf(complaints),
    });
  }

  return (
    <form className={pageStyles.form} onSubmit={submit}>
      <div className={pageStyles.formRow}>
        <TextInput label={t("subscriptionPlans.nameAr")} value={nameAr} onChange={setNameAr} maxLength={fieldLimits.subscriptionPlanName} required />
        <TextInput label={t("subscriptionPlans.nameEn")} dir="ltr" value={nameEn} onChange={setNameEn} maxLength={fieldLimits.subscriptionPlanName} required />
      </div>
      <PlanLimitField
        label={t("subscriptionPlans.maxActiveEmployeeAccounts")}
        hint={t("subscriptionPlans.maxActiveEmployeeAccountsHint")}
        draft={employees}
        onChange={setEmployees}
      />
      <PlanLimitField
        label={t("subscriptionPlans.maxComplaintsPerMonth")}
        hint={t("subscriptionPlans.maxComplaintsPerMonthHint")}
        draft={complaints}
        onChange={setComplaints}
      />
      <InfoNotice message={t("subscriptionPlans.lowerLimitNotice")} />
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("subscriptionPlans.cancel")}</Button>
        <Button type="submit" variant="primary" disabled={isSaving}>{t("subscriptionPlans.save")}</Button>
      </div>
    </form>
  );
}
