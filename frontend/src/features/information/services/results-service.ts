import { api } from "@/services/api";

import type { AboutStatistics } from "../types/results";

export async function getAboutStatistics() {
  const response = await api.get<AboutStatistics>("/api/v1/public/statistics/about");
  return response.data;
}
