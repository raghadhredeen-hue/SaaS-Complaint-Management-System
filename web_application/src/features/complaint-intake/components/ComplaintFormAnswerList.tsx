import { useTranslation } from "react-i18next";

import { ComplaintFormFieldType, type ComplaintFormAnswerResponse } from "../../../api-client/generated";
import { formFieldLabel } from "../../../dynamic-form-renderer/formFieldLabel";
import { formatNumberByLanguage } from "../../../localization/formatDateAndNumberByLanguage";
import { useDateFormatting } from "../../../localization/useDateFormatting";
import { useComplaintFormAnswers } from "../hooks/useComplaintForm";
import styles from "./ComplaintFormAnswerList.module.css";

/**
 * The customer's answers to the complaint form (FR-09) in the complaint's panel, for every party of the complaint,
 * with the labels of the version they filled. Nothing is shown for a complaint without answers.
 */
export function ComplaintFormAnswerList({ complaintId }: { complaintId: string }) {
  const { t, i18n } = useTranslation();
  const { formatDay } = useDateFormatting();
  const answers = useComplaintFormAnswers(complaintId);
  if (!answers.data?.length) return null;
  const titleId = `complaint-form-answers-title-${complaintId}`;

  function shown(answer: ComplaintFormAnswerResponse): string {
    if (answer.field_type === ComplaintFormFieldType.DATE) return formatDay(String(answer.answer));
    if (answer.field_type === ComplaintFormFieldType.NUMBER) return formatNumberByLanguage(Number(answer.answer), i18n.language);
    return String(answer.answer);
  }

  return (
    <section className={styles.section} aria-labelledby={titleId}>
      <h2 id={titleId} className={styles.title}>{t("complaintForm.answersTitle")}</h2>
      <dl className={styles.answers}>
        {answers.data.map((answer) => (
          <div key={answer.key} className={styles.answer}>
            <dt className={styles.label}>{formFieldLabel(answer, i18n.language)}</dt>
            <dd className={styles.value}>{shown(answer)}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
