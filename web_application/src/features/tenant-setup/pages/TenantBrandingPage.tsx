import { ImageUp, Palette, RotateCcw, Trash2 } from "lucide-react";
import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { apiErrorCode } from "../../../api-client/apiErrorCode";
import { Button } from "../../../design-system/Button";
import { ErrorNotice } from "../../../design-system/ErrorNotice";
import { LoadingSkeleton } from "../../../design-system/LoadingSkeleton";
import { ModalDialog } from "../../../design-system/ModalDialog";
import pageStyles from "../../../design-system/PageLayout.module.css";
import { TextInput } from "../../../design-system/TextInput";
import { useToast } from "../../../design-system/Toasts";
import { formatFileSizeByLanguage } from "../../../localization/formatDateAndNumberByLanguage";
import { brandShadesOf, isReadableUnderWhiteText } from "../../../tenant-branding/applyTenantBrandingToCssVariables";
import { useSignedInOrganizationBranding } from "../../../tenant-branding/usePublicTenantBranding";
import {
  TENANT_LOGO_RULES,
  tenantLogoFileProblem,
  useRemoveTenantLogo,
  useReplaceTenantLogo,
  useSetTenantBrandColor,
} from "../hooks/useTenantBranding";
import styles from "./TenantBrandingPage.module.css";

const PLATFORM_COLOR = "#2563EB"; // --primary of the light theme without a colour of the organization
const COLOR_PATTERN = /^#[0-9A-Fa-f]{6}$/;

/**
 * `/workspace/settings/branding` (Tenant Admin, FR-04): the organization's logo and its one main colour. Both show on
 * its login page, on every screen of its users and (the logo) in its emails. The colour must keep white text
 * readable; the dark theme takes a lighter shade of it by itself. The preview shows both before saving.
 */
export function TenantBrandingPage() {
  const { t, i18n } = useTranslation();
  const showToast = useToast();
  const branding = useSignedInOrganizationBranding();
  const setBrandColor = useSetTenantBrandColor();
  const replaceLogo = useReplaceTenantLogo();
  const removeLogo = useRemoveTenantLogo();
  const fileInput = useRef<HTMLInputElement>(null);
  const [color, setColor] = useState<string | null>(null);
  const [logoProblem, setLogoProblem] = useState<string | null>(null);
  const [confirmingRemoval, setConfirmingRemoval] = useState(false);

  useEffect(() => {
    if (branding && color === null) setColor(branding.brand_color ?? "");
  }, [branding, color]);

  if (!branding || color === null) return <LoadingSkeleton shape="form" rows={3} />;

  const savedColor = branding.brand_color ?? "";
  const isWellFormed = COLOR_PATTERN.test(color);
  const isReadable = isWellFormed && isReadableUnderWhiteText(color);
  const colorProblem = color === "" ? null : !isWellFormed ? t("tenantBranding.colorMalformed") : !isReadable ? t("tenantBranding.colorTooLight") : null;
  const shades = brandShadesOf(isReadable ? color : savedColor || PLATFORM_COLOR);
  const sizeLimit = formatFileSizeByLanguage(TENANT_LOGO_RULES.maximumSizeInBytes, i18n.language);

  function saveColor(event: FormEvent) {
    event.preventDefault();
    setBrandColor.mutate(color!.toUpperCase(), { onSuccess: () => showToast(t("tenantBranding.colorSaved")) });
  }

  function restorePlatformColor() {
    setBrandColor.mutate(null, {
      onSuccess: () => {
        setColor("");
        showToast(t("tenantBranding.colorRestored"));
      },
    });
  }

  function chooseLogo(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = ""; // choosing the same file again still sends it
    if (!file) return;
    const problem = tenantLogoFileProblem(file);
    if (problem) {
      setLogoProblem(t(`tenantBranding.logoProblem.${problem}`, { size: sizeLimit }));
      return;
    }
    setLogoProblem(null);
    replaceLogo.mutate(file, { onSuccess: () => showToast(t("tenantBranding.logoSaved")) });
  }

  function confirmRemoval() {
    removeLogo.mutate(undefined, {
      onSuccess: () => {
        setConfirmingRemoval(false);
        showToast(t("tenantBranding.logoRemoved"));
      },
    });
  }

  const logoError = logoProblem ?? (replaceLogo.error ? t(`apiErrors.${apiErrorCode(replaceLogo.error)}`) : null);

  return (
    <section className={pageStyles.page}>
      <header className={pageStyles.header}>
        <div>
          <h1>{t("tenantBranding.title")}</h1>
          <p className={pageStyles.intro}>{t("tenantBranding.intro")}</p>
        </div>
      </header>

      <section className={`${pageStyles.card} ${pageStyles.form}`} aria-labelledby="tenant-logo-title">
        <h2 id="tenant-logo-title" className={styles.sectionTitle}>{t("tenantBranding.logoTitle")}</h2>
        <div className={styles.logoRow}>
          <span className={styles.logoPreview}>
            {branding.logo_url ? (
              <img src={branding.logo_url} alt={t("tenantBranding.currentLogo")} />
            ) : (
              <span className={styles.noLogo}>{t("tenantBranding.noLogo")}</span>
            )}
          </span>
          <p className={styles.hint}>{t("tenantBranding.logoRules", { size: sizeLimit })}</p>
        </div>
        {logoError && <ErrorNotice message={logoError} />}
        <input ref={fileInput} type="file" accept={TENANT_LOGO_RULES.accept} className={styles.fileInput} onChange={chooseLogo} tabIndex={-1} aria-hidden="true" />
        <div className={styles.actions}>
          <Button variant="primary" icon={ImageUp} disabled={replaceLogo.isPending} onClick={() => fileInput.current?.click()}>
            {replaceLogo.isPending ? t("tenantBranding.uploading") : branding.logo_url ? t("tenantBranding.changeLogo") : t("tenantBranding.chooseLogo")}
          </Button>
          {branding.logo_url && (
            <Button variant="secondary" icon={Trash2} onClick={() => setConfirmingRemoval(true)}>{t("tenantBranding.removeLogo")}</Button>
          )}
        </div>
      </section>

      <form className={`${pageStyles.card} ${pageStyles.form}`} onSubmit={saveColor} aria-labelledby="tenant-color-title">
        <h2 id="tenant-color-title" className={styles.sectionTitle}>{t("tenantBranding.colorTitle")}</h2>
        <p className={styles.hint}>{t("tenantBranding.colorRules")}</p>
        <div className={styles.colorRow}>
          <label className={styles.colorSwatch}>
            <span className={styles.visuallyHidden}>{t("tenantBranding.colorPicker")}</span>
            <input type="color" value={isWellFormed ? color.toLowerCase() : PLATFORM_COLOR.toLowerCase()} onChange={(event) => setColor(event.target.value.toUpperCase())} />
          </label>
          <TextInput label={t("tenantBranding.colorCode")} value={color} onChange={(value) => setColor(value.trim())} placeholder={PLATFORM_COLOR} dir="ltr" />
        </div>
        {colorProblem && <ErrorNotice message={colorProblem} />}
        {setBrandColor.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(setBrandColor.error)}`)} />}

        <div className={styles.previews} aria-label={t("tenantBranding.preview")}>
          <div className={styles.previewLight}>
            <span className={styles.previewLabel}>{t("tenantBranding.previewLight")}</span>
            <span className={styles.previewButton} style={{ backgroundColor: shades.light.primary, color: shades.light.foreground }}>
              {t("tenantBranding.previewButton")}
            </span>
            <span style={{ color: shades.light.primary }}>{t("tenantBranding.previewLink")}</span>
          </div>
          <div className={styles.previewDark}>
            <span className={styles.previewLabel}>{t("tenantBranding.previewDark")}</span>
            <span className={styles.previewButton} style={{ backgroundColor: shades.dark.primary, color: shades.dark.foreground }}>
              {t("tenantBranding.previewButton")}
            </span>
            <span style={{ color: shades.dark.primary }}>{t("tenantBranding.previewLink")}</span>
          </div>
        </div>

        <div className={styles.actions}>
          <Button type="submit" variant="primary" icon={Palette} disabled={setBrandColor.isPending || !isReadable || color.toUpperCase() === savedColor}>
            {t("tenantBranding.saveColor")}
          </Button>
          {savedColor && (
            <Button variant="secondary" icon={RotateCcw} disabled={setBrandColor.isPending} onClick={restorePlatformColor}>
              {t("tenantBranding.restorePlatformColor")}
            </Button>
          )}
        </div>
      </form>

      <ModalDialog isOpen={confirmingRemoval} title={t("tenantBranding.removeLogoTitle")} onClose={() => setConfirmingRemoval(false)}>
        <p className={styles.hint}>{t("tenantBranding.removeLogoConfirm")}</p>
        {removeLogo.error && <ErrorNotice message={t(`apiErrors.${apiErrorCode(removeLogo.error)}`)} />}
        <div className={pageStyles.formActions}>
          <Button variant="secondary" onClick={() => setConfirmingRemoval(false)}>{t("tenantBranding.cancel")}</Button>
          <Button variant="destructive" icon={Trash2} disabled={removeLogo.isPending} onClick={confirmRemoval}>
            {t("tenantBranding.removeLogoAction")}
          </Button>
        </div>
      </ModalDialog>
    </section>
  );
}
