import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "./styles/design_tokens.css";
import "./styles/interface_font.css";
import "./styles/base_reset.css";
import "./theme/themeStore"; // applies the stored theme before the first render
import "./localization/i18nInitialization";
import { configureApiHttpClient } from "./api-client/apiHttpClient";
import { AppProviders } from "./app/AppProviders";
import { AppRouter } from "./app/AppRouter";

configureApiHttpClient();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <AppProviders>
      <AppRouter />
    </AppProviders>
  </StrictMode>,
);
