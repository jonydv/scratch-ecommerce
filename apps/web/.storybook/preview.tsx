import type { Preview } from "@storybook/nextjs-vite";
import { NextIntlClientProvider } from "next-intl";
import { useEffect } from "react";
import "../src/app/globals.css";
import { LOCALE, TIME_ZONE } from "../src/i18n/config";
import messages from "../src/messages/es-AR.json";
import { fontClassNames } from "../src/styles/font";

const preview: Preview = {
  decorators: [
    function Providers(Story) {
      // Dialogs render on <body>, so the font variable goes on the root element.
      useEffect(() => {
        document.documentElement.lang = LOCALE;
        document.documentElement.classList.add(...fontClassNames);
      }, []);

      return (
        <NextIntlClientProvider locale={LOCALE} timeZone={TIME_ZONE} messages={messages}>
          <Story />
        </NextIntlClientProvider>
      );
    },
  ],
  parameters: {
    nextjs: { appDirectory: true },
    // An accessibility violation fails the test, not just the panel.
    a11y: { test: "error" },
  },
};

export default preview;
