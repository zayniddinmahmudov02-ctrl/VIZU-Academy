import { api } from "@/src/services/api";

// Header panel numbers (backend app/services/site_stats.py): aggregates only, any signed-in account.
export interface SiteStats {
  subscribers: number;
  online: number;
  online_window_seconds: number;
  as_of: string;
}

export async function getSiteStats(): Promise<SiteStats> {
  return (await api.get<SiteStats>("/api/v1/site-stats")).data;
}
