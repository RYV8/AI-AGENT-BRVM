import type { ReactNode } from "react";

import { AppLayout } from "@/components/brvm/AppLayout";
import { requireCurrentServerSession } from "@/lib/server-auth";

export default async function AgentAppLayout({ children }: { children: ReactNode }) {
  const session = await requireCurrentServerSession("/app");
  return <AppLayout authUser={session.user!}>{children}</AppLayout>;
}
