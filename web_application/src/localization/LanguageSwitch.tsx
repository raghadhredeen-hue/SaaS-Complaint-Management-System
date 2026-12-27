import { Languages } from "lucide-react";

import { Button } from "../design-system/Button";
import { useLanguageSwitch } from "./useLanguageSwitch";

/** Switches the interface between Arabic and English (FR-28); the direction follows (useDocumentDirection). */
export function LanguageSwitch() {
  const { nextLanguage, nextLanguageName, switchLanguage } = useLanguageSwitch();
  return (
    <Button variant="ghost" icon={Languages} onClick={switchLanguage} lang={nextLanguage}>
      {nextLanguageName}
    </Button>
  );
}
