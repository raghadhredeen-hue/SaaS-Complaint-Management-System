import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";
import { useToast } from "../../../design-system/Toasts";
import { useAiAnalysisSettings, useReviseAiAnalysisSettings } from "../hooks/useAiAnalysisSettings";

/** `/workspace/settings/ai-analysis` (Tenant Admin, FR-36): below the threshold a complaint goes to manual review. */
export function AiAnalysisSettingsPage() {
  const { t } = useTranslation();
  const settings = useAiAnalysisSettings();
  const revise = useReviseAiAnalysisSettings();
  const showToast = useToast();
  const [threshold, setThreshold] = useState("");

  useEffect(() => {
    if (settings.data) setThreshold(String(settings.data.classification_confidence_threshold));
  }, [settings.data]);

  function submit(event: FormEvent) {
    event.preventDefault();
    revise.mutate(
      { classification_confidence_threshold: Number(threshold) },
      { onSuccess: () => showToast(t("aiAnalysisSettings.saved")) },
    );
  }

  if (settings.isPending) return <LoadingSkeleton shape="form" rows={3} />;

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("aiAnalysisSettings.title")}</h1>
          <p className={pageStyles.intro}>{t("aiAnalysisSettings.intro")}</p>
        </div>
      </header>
      {revise.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(revise.error)}`)} />}
      <form className={`${pageStyles.card} ${pageStyles.form}`} onSubmit={submit}>
        <TextInput
          label={t("aiAnalysisSettings.threshold")}
          hint={t("aiAnalysisSettings.thresholdHint")}
          value={threshold}
          onChange={setThreshold}
          inputMode="decimal"
          required
        />
        <div className={pageStyles.formActions}>
          <Button type="submit" variant="primary" disabled={revise.isPending}>{t("aiAnalysisSettings.save")}</Button>
        </div>
      </form>
    </section>
  );
}
