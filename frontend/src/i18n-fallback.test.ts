import { describe, expect, it, vi } from "vitest";

vi.mock("next-intl/server", () => ({ getRequestConfig: (config: unknown) => config }));

import en from "../messages/en.json";
import ru from "../messages/ru.json";
import { withEnglishUnderneath } from "./i18n";

function flattenedKeys(value: unknown, prefix = ""): string[] {
  if (typeof value === "string") return [prefix];
  return Object.entries(value as Record<string, unknown>).flatMap(([key, child]) =>
    flattenedKeys(child, prefix ? `${prefix}.${key}` : key),
  );
}

describe("Russian English fallback", () => {
  it("uses current English for keys absent from a partial catalog", () => {
    const messages = withEnglishUnderneath({
      auth: { signInHeading: ru.auth.signInHeading },
    }) as typeof en;

    expect(messages.admin.appAdmin).toBe(en.admin.appAdmin);
    expect(messages.accountActivity.description).toBe(en.accountActivity.description);
  });

  it("keeps an explicit Russian translation above the English catalog", () => {
    const messages = withEnglishUnderneath(ru) as typeof en;

    expect(messages.auth.signInHeading).toBe(ru.auth.signInHeading);
    expect(messages.auth.signInHeading).not.toBe(en.auth.signInHeading);
  });

  it("keeps only current schema keys and at least 70% explicit coverage", () => {
    const englishKeys = new Set(flattenedKeys(en));
    const russianKeys = flattenedKeys(ru);

    expect(russianKeys.filter((key) => !englishKeys.has(key))).toEqual([]);
    expect(russianKeys.length / englishKeys.size).toBeGreaterThanOrEqual(0.7);
  });
});
