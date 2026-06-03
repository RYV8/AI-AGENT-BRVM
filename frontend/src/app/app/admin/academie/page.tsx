import type { Metadata } from "next";

import { AcademyAdminPage } from "@/components/brvm/AcademyAdminPage";
import { getAdminAcademyOverview } from "@/lib/api";
import { getServerCookieHeader, requireCurrentServerPageAccess } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Admin Academie - BRVM Insight",
};

export default async function AdminAcademyPageRoute() {
  await requireCurrentServerPageAccess("app.admin_academy", "/app/admin/academie");
  const overview = await getAdminAcademyOverview({ cookieHeader: getServerCookieHeader() });
  return <AcademyAdminPage overview={overview} />;
}
