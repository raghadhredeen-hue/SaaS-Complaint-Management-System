import { useState } from "react";

import { Button } from "./Button";
import { ErrorNotice } from "./ErrorNotice";
import { ModalDialog } from "./ModalDialog";
import pageStyles from "./PageLayout.module.css";
import { SelectInput } from "./SelectInput";

/** Pick one option and confirm. Generic: the caller gives the texts, the options and what confirming does. */
interface ChoiceDialogProps {
  isOpen: boolean;
  title: string;
  label: string;
  placeholder: string;
  confirmLabel: string;
  cancelLabel: string;
  options: ReadonlyArray<{ value: string; label: string }>;
  initialValue?: string;
  isSending: boolean;
  errorMessage?: string;
  onConfirm: (value: string) => void;
  onClose: () => void;
}

export function ChoiceDialog(props: ChoiceDialogProps) {
  const [value, setValue] = useState(props.initialValue ?? "");

  return (
    <ModalDialog isOpen={props.isOpen} title={props.title} onClose={props.onClose}>
      {props.errorMessage && <ErrorNotice message={props.errorMessage} />}
      <SelectInput label={props.label} placeholder={props.placeholder} value={value} onChange={setValue} options={props.options} />
      <div className={pageStyles.formActions}>
        <Button variant="secondary" onClick={props.onClose}>{props.cancelLabel}</Button>
        <Button variant="primary" disabled={props.isSending || !value} onClick={() => props.onConfirm(value)}>
          {props.confirmLabel}
        </Button>
      </div>
    </ModalDialog>
  );
}
