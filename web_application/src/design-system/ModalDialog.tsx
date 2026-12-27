import { useEffect, useRef, type ReactNode } from "react";

import styles from "./ModalDialog.module.css";

interface ModalDialogProps {
  isOpen: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}

/** The native <dialog>: focus trapping, Escape to close and the backdrop come from the browser. */
export function ModalDialog({ isOpen, title, onClose, children }: ModalDialogProps) {
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    if (isOpen && !dialog.current?.open) dialog.current?.showModal();
    if (!isOpen && dialog.current?.open) dialog.current.close();
  }, [isOpen]);

  return (
    <dialog ref={dialog} className={styles.dialog} onClose={onClose} aria-labelledby="modal-dialog-title">
      <h2 id="modal-dialog-title" className={styles.title}>{title}</h2>
      <div className={styles.body}>{isOpen && children}</div>
    </dialog>
  );
}
