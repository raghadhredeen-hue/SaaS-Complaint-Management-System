import { useState, type ChangeEvent, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import type { PriorityLevelDefinitionRequest, PriorityLevelResponse } from "../../../api-client/generated";
import { fieldLimits } from "../../../api-client/schemaLimits";
import { Button } from "../../../design-system/Button";
import { TextInput } from "../../../design-system/TextInput";
import pageStyles from "../../../design-system/PageLayout.module.css";
import styles from "./PriorityLevelForm.module.css";

/** The form only (SRP): it collects the fields and hands them to `onSubmit`. It never calls the API. */
interface PriorityLevelFormProps {
  initialLevel?: PriorityLevelResponse;
  isSaving: boolean;
  onSubmit: (values: PriorityLevelDefinitionRequest) => void;
  onCancel: () => void;
}

export function PriorityLevelForm({ initialLevel, isSaving, onSubmit, onCancel }: PriorityLevelFormProps) {
  const { t } = useTranslation();
  const [nameAr, setNameAr] = useState(initialLevel?.name_ar ?? "");
  const [nameEn, setNameEn] = useState(initialLevel?.name_en ?? "");
  const [minimumUrgencyScore, setMinimumUrgencyScore] = useState(String(initialLevel?.minimum_urgency_score ?? ""));
  const [triggerKeywordsText, setTriggerKeywordsText] = useState((initialLevel?.trigger_keywords ?? []).join("\n"));
  const [isFallback, setIsFallback] = useState(initialLevel?.is_fallback_when_assessment_fails ?? false);
  const [dueWithinDaysText, setDueWithinDaysText] = useState(
    initialLevel?.due_within_days ? String(initialLevel.due_within_days) : "",
  );

  function submit(event: FormEvent) {
    event.preventDefault();
    onSubmit({
      name_ar: nameAr,
      name_en: nameEn,
      minimum_urgency_score: Number(minimumUrgencyScore),
      // The server trims, removes duplicates and keeps the order; one keyword per line here.
      trigger_keywords: triggerKeywordsText.split("\n"),
      is_fallback_when_assessment_fails: isFallback,
      // Empty: no default due date for this level (FR-34). The server checks the range again.
      due_within_days: dueWithinDaysText.trim() === "" ? null : Number(dueWithinDaysText),
    });
  }

  return (
    <form className={pageStyles.form} onSubmit={submit}>
      <div className={pageStyles.formRow}>
        <TextInput label={t("priorityLevels.nameAr")} value={nameAr} onChange={setNameAr} maxLength={fieldLimits.priorityLevelName} required />
        <TextInput label={t("priorityLevels.nameEn")} value={nameEn} onChange={setNameEn} maxLength={fieldLimits.priorityLevelName} required />
      </div>
      <TextInput
        label={t("priorityLevels.minimumUrgencyScore")}
        hint={t("priorityLevels.minimumUrgencyScoreHint")}
        value={minimumUrgencyScore}
        onChange={setMinimumUrgencyScore}
        inputMode="decimal"
        required
      />
      <TextInput
        label={t("priorityLevels.triggerKeywords")}
        hint={t("priorityLevels.triggerKeywordsHint")}
        value={triggerKeywordsText}
        onChange={setTriggerKeywordsText}
        multiline
      />
      <TextInput
        label={t("priorityLevels.dueWithinDays")}
        hint={t("priorityLevels.dueWithinDaysHint", { maximum: fieldLimits.dueWithinDaysMaximum })}
        value={dueWithinDaysText}
        onChange={(value) => setDueWithinDaysText(value.replace(/\D/g, ""))}
        inputMode="numeric"
        optional
      />
      <label className={styles.fallbackChoice}>
        <input
          type="checkbox"
          checked={isFallback}
          onChange={(event: ChangeEvent<HTMLInputElement>) => setIsFallback(event.target.checked)}
        />
        {t("priorityLevels.isFallback")}
      </label>
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={onCancel}>{t("priorityLevels.cancel")}</Button>
        <Button type="submit" variant="primary" disabled={isSaving}>{t("priorityLevels.save")}</Button>
      </div>
    </form>
  );
}
