import { CircleCheck, X } from "lucide-react";
import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { IconSize } from "./iconSize";
import styles from "./Toasts.module.css";

/**
 * Short confirmations after an action succeeds (saved, status changed...), at the bottom of the screen.
 * Each one closes by itself after a few seconds or with its × button; errors stay next to what failed (ErrorNotice).
 * Screen readers hear each one (a polite live region).
 */
const TOAST_DURATION_MS = 5000;
const MAXIMUM_TOASTS_SHOWN = 3;

interface Toast {
  id: number;
  message: string;
}

const ToastContext = createContext<((message: string) => void) | null>(null);

export function ToastProvider({ children }: { children: ReactNode }) {
  const { t } = useTranslation();
  const [toasts, setToasts] = useState<Toast[]>([]);
  const nextId = useRef(1);

  const dismiss = useCallback((id: number) => setToasts((shown) => shown.filter((toast) => toast.id !== id)), []);
  const showToast = useCallback(
    (message: string) => {
      const id = nextId.current++;
      setToasts((shown) => [...shown, { id, message }].slice(-MAXIMUM_TOASTS_SHOWN));
      window.setTimeout(() => dismiss(id), TOAST_DURATION_MS);
    },
    [dismiss],
  );

  return (
    <ToastContext.Provider value={showToast}>
      {children}
      <div className={styles.region} role="status" aria-live="polite">
        {toasts.map((toast) => (
          <div key={toast.id} className={styles.toast}>
            <CircleCheck size={IconSize.medium} className={styles.icon} aria-hidden="true" />
            <span className={styles.message} dir="auto">{toast.message}</span>
            <button
              type="button"
              className={styles.close}
              aria-label={t("toast.close")}
              title={t("toast.close")}
              onClick={() => dismiss(toast.id)}
            >
              <X size={IconSize.small} aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

/** `showToast(message)`: confirms an action that succeeded. */
export function useToast(): (message: string) => void {
  const showToast = useContext(ToastContext);
  if (!showToast) throw new Error("useToast is used outside ToastProvider");
  return showToast;
}
