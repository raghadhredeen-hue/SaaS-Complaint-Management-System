import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import type { SubscriptionPlanResponse } from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import { InfoNotice } from "../../../design-system/InfoNotice";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { SelectInput } from "../../../design-system/SelectInput";
import { planOptionLabel } from "../subscriptionPlanTexts";

/**
 * The form only (SRP): an organization's subscription plan (FR-02), each choice with its two limits. It never calls
 * the API. A note says the new limits apply from the next request and that what already exists stays.
 */
export function TenantPlanForm({ plans, initialPlanId, isSaving, onSubmit, onCancel }: {
  plans: readonly SubscriptionPlanResponse[];
  initialPlanId: string | null | undefined;
  isSaving: boolean;
  onSubmit: (subscriptionPlanId: string) => void;
  onCancel: () => void;
}) {
  const { t, i18n } = useTranslation();
  const [planId, setPlanId] = useState(initialPlanId ?? "");

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit(planId);
  }

  return (
    <form className={pageStyles.form} onSubmit={submit}>
      <SelectInput
        label={t("platform.plan")}
        value={planId}
        onChange={setPlanId}
        required
        placeholder={planId ? undefined : ""}
        options={plans.map((plan) => ({ value: plan.subscription_plan_id, label: planOptionLabel(plan, t, i18n.language) }))}
      />
      <InfoNotice message={t("platform.changePlanNotice")} />
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("platform.cancel")}</Button>
        <Button type="submit" variant="primary" disabled={isSaving || !planId || planId === initialPlanId}>{t("platform.savePlan")}</Button>
      </div>
    </form>
  );
}
