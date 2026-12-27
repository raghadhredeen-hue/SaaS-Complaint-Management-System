import type { TFunction } from "i18next";

import type { SubscriptionPlanResponse } from "../../api-client/generated";
import { formatNumberByLanguage } from "../../localization/formatDateAndNumberByLanguage";

/** A plan's name in the interface language. */
export function planName(plan: { name_ar: string; name_en: string }, language: string): string {
  return language.startsWith("ar") ? plan.name_ar : plan.name_en;
}

/** "10 employees" or "no employee limit". */
export function employeesLimitText(maximum: number | null, t: TFunction, language: string): string {
  return maximum === null
    ? t("subscriptionPlans.noEmployeesLimit")
    : t("subscriptionPlans.employeesLimit", { count: maximum, number: formatNumberByLanguage(maximum, language) });
}

/** "500 complaints a month" or "no complaint limit". */
export function complaintsLimitText(maximum: number | null, t: TFunction, language: string): string {
  return maximum === null
    ? t("subscriptionPlans.noComplaintsLimit")
    : t("subscriptionPlans.complaintsLimit", { count: maximum, number: formatNumberByLanguage(maximum, language) });
}

/** One choice in "Change plan": "Advanced: 50 employees, 3,000 complaints a month", the default plan marked. */
export function planOptionLabel(plan: SubscriptionPlanResponse, t: TFunction, language: string): string {
  return t(plan.is_default ? "subscriptionPlans.defaultOptionWithLimits" : "subscriptionPlans.optionWithLimits", {
    name: planName(plan, language),
    employees: employeesLimitText(plan.max_active_employee_accounts, t, language),
    complaints: complaintsLimitText(plan.max_complaints_per_month, t, language),
  });
}
