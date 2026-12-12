import { redirect } from "next/navigation";

import type { Locale } from "@/lib/locales";
import { invitationFlowFrom, pendingLandingFor, registerHref } from "@/lib/invitation-links";

/**
 * Compatibility redirect for old console links. The public gateway owns the
 * bare `/register` path for MCP OAuth dynamic client registration, while
 * locale-prefixed legacy links still reach Next.js and should not render a
 * second registration page.
 */
export default async function LegacyRegisterPage({
  params,
  searchParams,
}: {
  params: Promise<{ locale: Locale }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const [{ locale }, query] = await Promise.all([params, searchParams]);
  const returnTo = typeof query.returnTo === "string" ? query.returnTo : null;
  const flow = invitationFlowFrom(returnTo);
  const search = flow ? new URLSearchParams({ returnTo: pendingLandingFor(flow) }).toString() : "";
  redirect(registerHref(search, locale));
}
