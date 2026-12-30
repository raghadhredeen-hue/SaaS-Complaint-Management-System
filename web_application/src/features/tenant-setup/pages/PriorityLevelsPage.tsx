import { Pencil, Plus, Power, PowerOff, Star } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { TFunction } from "i18next";

import type { PriorityLevelDefinitionRequest, PriorityLevelResponse } from "../../../api-client/generated";
import { Button } from "../../../design-system/Button";
import { EmptyState } from "../../../design-system/EmptyState";
import { IconButton } from "../../../design-system/IconButton";
import tableStyles from "../../../design-system/DataTable.module.css";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TableContainer } from "../../../design-system/TableContainer";
import { useToast } from "../../../design-system/Toasts";
import { NARROW_SCREEN_QUERY, useMediaQuery } from "../../../design-system/useMediaQuery";
import { PriorityLevelBadge } from "../components/PriorityLevelBadge";
import { PriorityLevelForm } from "../components/PriorityLevelForm";
import { useDefinePriorityLevel, usePriorityLevels, useRevisePriorityLevel } from "../hooks/usePriorityLevels";
import styles from "./PriorityLevelsPage.module.css";
import { apiErrorCode } from "../../../api-client/apiErrorCode";

/**
 * `/workspace/settings/priority-levels` (Tenant Admin, ADR-016). Composes the hook and the form; no rules here. A table
 * on wide screens, cards on phones.
 */

type EditorState = { mode: "closed" } | { mode: "define" } | { mode: "revise"; level: PriorityLevelResponse };

export function PriorityLevelsPage() {
  const { t, i18n } = useTranslation();
  const keywordList = new Intl.ListFormat(i18n.language, { type: "unit" });
  const priorityLevels = usePriorityLevels({ includeInactive: true });
  const definePriorityLevel = useDefinePriorityLevel();
  const revisePriorityLevel = useRevisePriorityLevel();
  const showToast = useToast();
  const [editor, setEditor] = useState<EditorState>({ mode: "closed" });
  const isNarrow = useMediaQuery(NARROW_SCREEN_QUERY);
  const lastError = definePriorityLevel.error ?? revisePriorityLevel.error;

  function submitForm(values: PriorityLevelDefinitionRequest) {
    const closeEditor = {
      onSuccess: () => {
        setEditor({ mode: "closed" });
        showToast(t("priorityLevels.saved"));
      },
    };
    if (editor.mode === "revise") {
      revisePriorityLevel.mutate({ priorityLevelId: editor.level.priority_level_id, requestBody: values }, closeEditor);
    } else {
      definePriorityLevel.mutate(values, closeEditor);
    }
  }

  function revise(level: PriorityLevelResponse, requestBody: Parameters<typeof revisePriorityLevel.mutate>[0]["requestBody"]) {
    revisePriorityLevel.mutate(
      { priorityLevelId: level.priority_level_id, requestBody },
      { onSuccess: () => showToast(t("priorityLevels.saved")) },
    );
  }

  /** FR-34: the days from submission to a complaint's default due date at this level, or none. */
  function dueWithinDays(level: PriorityLevelResponse) {
    return level.due_within_days
      ? t("priorityLevels.dueWithinDaysValue", { count: level.due_within_days })
      : t("priorityLevels.noDueDate");
  }

  function levelName(level: PriorityLevelResponse) {
    return (
      <>
        <PriorityLevelBadge level={level} />
        {level.is_fallback_when_assessment_fails && (
          <span className={styles.fallbackMark}>{t("priorityLevels.fallbackBadge")}</span>
        )}
      </>
    );
  }

  function rowActions(level: PriorityLevelResponse) {
    return (
      <>
        <IconButton icon={Pencil} label={t("priorityLevels.edit")} onClick={() => setEditor({ mode: "revise", level })} />
        {level.is_active && !level.is_fallback_when_assessment_fails && (
          <IconButton
            icon={Star}
            label={t("priorityLevels.makeFallback")}
            onClick={() => revise(level, { is_fallback_when_assessment_fails: true })}
          />
        )}
        <IconButton
          icon={level.is_active ? PowerOff : Power}
          label={level.is_active ? t("priorityLevels.deactivate") : t("priorityLevels.activate")}
          onClick={() => revise(level, { is_active: !level.is_active })}
        />
      </>
    );
  }

  if (priorityLevels.isPending) return <LoadingSkeleton shape="table" />;

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("priorityLevels.title")}</h1>
          <p className={pageStyles.intro}>{t("priorityLevels.intro")}</p>
        </div>
        <Button variant="primary" icon={Plus} onClick={() => setEditor({ mode: "define" })}>
          {t("priorityLevels.add")}
        </Button>
      </header>

      {lastError && <ErrorNotice message={priorityLevelErrorMessage(lastError, t)} />}

      {priorityLevels.data?.length ? (isNarrow ? (
        <ul className={styles.cards}>
          {priorityLevels.data.map((level) => (
            <li
              key={level.priority_level_id}
              className={level.is_active ? styles.card : `${styles.card} ${styles.inactiveCard}`}
              onDoubleClick={() => setEditor({ mode: "revise", level })}
              title={t("priorityLevels.edit")}
            >
              <div className={styles.cardTop}>
                <div>{levelName(level)}</div>
                <div className={styles.cardActions}>{rowActions(level)}</div>
              </div>
              <div className={styles.facts}>
                <div>
                  <span className={styles.factLabel}>{t("priorityLevels.rank")}</span>
                  {level.urgency_rank ?? t("priorityLevels.inactiveBadge")}
                </div>
                <div>
                  <span className={styles.factLabel}>{t("priorityLevels.minimumUrgencyScore")}</span>
                  {level.minimum_urgency_score.toFixed(2)}
                </div>
                <div>
                  <span className={styles.factLabel}>{t("priorityLevels.dueWithinDays")}</span>
                  {dueWithinDays(level)}
                </div>
                {level.trigger_keywords.length > 0 && (
                  <div>
                    <span className={styles.factLabel}>{t("priorityLevels.triggerKeywords")}</span>
                    {keywordList.format(level.trigger_keywords)}
                  </div>
                )}
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <TableContainer>
        <table className={tableStyles.table}>
          <thead>
            <tr>
              <th>{t("priorityLevels.rank")}</th>
              <th>{t("priorityLevels.level")}</th>
              <th>{t("priorityLevels.minimumUrgencyScore")}</th>
              <th>{t("priorityLevels.dueWithinDays")}</th>
              <th>{t("priorityLevels.triggerKeywords")}</th>
              <th><span className="visually-hidden">{t("layout.actions")}</span></th>
            </tr>
          </thead>
          <tbody>
            {priorityLevels.data.map((level) => (
              <tr
                key={level.priority_level_id}
                className={level.is_active ? undefined : tableStyles.inactiveRow}
                onDoubleClick={() => setEditor({ mode: "revise", level })}
                title={t("priorityLevels.edit")}
              >
                <td>{level.urgency_rank ?? t("priorityLevels.inactiveBadge")}</td>
                <td>{levelName(level)}</td>
                <td>{level.minimum_urgency_score.toFixed(2)}</td>
                <td className={tableStyles.nowrapCell}>{dueWithinDays(level)}</td>
                <td>{keywordList.format(level.trigger_keywords)}</td>
                <td className={tableStyles.rowActions}>{rowActions(level)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        </TableContainer>
      )) : (
        <EmptyState message={t("priorityLevels.empty")} />
      )}

      <ModalDialog
        isOpen={editor.mode !== "closed"}
        title={editor.mode === "revise" ? t("priorityLevels.edit") : t("priorityLevels.add")}
        onClose={() => setEditor({ mode: "closed" })}
      >
        {editor.mode !== "closed" && (
          <PriorityLevelForm
            initialLevel={editor.mode === "revise" ? editor.level : undefined}
            isSaving={definePriorityLevel.isPending || revisePriorityLevel.isPending}
            onSubmit={submitForm}
            onCancel={() => setEditor({ mode: "closed" })}
          />
        )}
      </ModalDialog>
    </section>
  );
}

/** A refused set names the rule it broke (`details.reason`), so the admin knows what to fix. */
function priorityLevelErrorMessage(error: unknown, t: TFunction): string {
  const reason = (error as { body?: { details?: { reason?: string } } }).body?.details?.reason;
  if (apiErrorCode(error) === "priority_level_set_invalid" && reason) {
    return t(`priorityLevels.setRules.${reason}`);
  }
  return t(`apiErrors.${apiErrorCode(error)}`);
}
