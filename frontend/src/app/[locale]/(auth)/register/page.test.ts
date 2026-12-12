import { beforeEach, describe, expect, it, vi } from "vitest";

const redirect = vi.hoisted(() => vi.fn());
vi.mock("next/navigation", () => ({ redirect }));

import LegacyRegisterPage from "./page";

const FLOW = "0123456789abcdef0123456789abcdef";

describe("legacy registration redirect", () => {
  beforeEach(() => redirect.mockReset());

  it("keeps only a valid staged invitation returnTo on the Russian signup route", async () => {
    const returnTo = `/ru/invitations/pending?flow=${FLOW}`;

    await LegacyRegisterPage({
      params: Promise.resolve({ locale: "ru" }),
      searchParams: Promise.resolve({ returnTo, ignored: "drop-me" }),
    });

    expect(redirect).toHaveBeenCalledWith(
      `/ru/signup?${new URLSearchParams({ returnTo }).toString()}`,
    );
  });

  it("drops an unrelated returnTo and unrelated query parameters", async () => {
    await LegacyRegisterPage({
      params: Promise.resolve({ locale: "en" }),
      searchParams: Promise.resolve({ returnTo: "/agents", ignored: "drop-me" }),
    });

    expect(redirect).toHaveBeenCalledWith("/signup");
  });
});
