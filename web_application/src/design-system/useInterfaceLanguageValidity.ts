import { useCallback, useEffect, useRef, type SyntheticEvent } from "react";
import { useTranslation } from "react-i18next";

type ValidatedElement = HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement;

/**
 * The browser's own message for an empty or malformed field is in the browser's language. In a form the browser
 * checks (no `noValidate`), the field shows the interface's text instead (FR-28): «هذا الحقل مطلوب.» /
 * "This field is required.", and the email message for an email field. Other cases keep the browser's message.
 * The message is cleared whenever the value changes, so a corrected field is never held back by an old one.
 */
export function useInterfaceLanguageValidity(value: string) {
  const { t } = useTranslation();
  const element = useRef<ValidatedElement | null>(null);

  useEffect(() => {
    element.current?.setCustomValidity("");
  }, [value]);

  const ref = useCallback((node: ValidatedElement | null) => {
    element.current = node;
  }, []);

  const onInvalid = useCallback((event: SyntheticEvent<ValidatedElement>) => {
    const field = event.currentTarget;
    field.setCustomValidity("");
    if (field.validity.valueMissing) field.setCustomValidity(t("validation.required"));
    else if (field.validity.typeMismatch && field.type === "email") field.setCustomValidity(t("validation.email"));
  }, [t]);

  return { ref, onInvalid };
}
