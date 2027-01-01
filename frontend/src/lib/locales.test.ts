import { describe, expect, it } from "vitest";

import { localeDateTag, locales } from "./locales";

describe("Russian locale framework", () => {
  it("serves Russian as an application locale", () => {
    expect(locales).toContain("ru");
  });

  it("formats Russian dates with the Russian regional tag", () => {
    expect(localeDateTag("ru")).toBe("ru-RU");
  });
});
