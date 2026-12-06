import { describe, expect, it, vi } from "vitest";

vi.mock("next-intl/server", () => ({ getRequestConfig: (config: unknown) => config }));

import en from "../messages/en.json";
import ru from "../messages/ru.json";
import { withEnglishUnderneath } from "./i18n";

describe("Russian English fallback", () => {
  it("uses current English for changed and newly introduced messages", () => {
    const messages = withEnglishUnderneath(ru) as typeof en;

    expect(messages.admin.appAdmin).toBe(en.admin.appAdmin);
    expect(messages.accountActivity.description).toBe(en.accountActivity.description);
  });

  it("keeps an explicit Russian translation above the English catalog", () => {
    const messages = withEnglishUnderneath(ru) as typeof en;

    expect(messages.auth.signInHeading).toBe(ru.auth.signInHeading);
    expect(messages.auth.signInHeading).not.toBe(en.auth.signInHeading);
  });
});
