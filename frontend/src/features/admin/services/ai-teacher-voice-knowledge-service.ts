import { api } from "@/src/services/api";

const BASE = "/api/v1/admin/ai-teacher/voice/knowledge";

export interface VoiceKnowledgeEntry {
  id: string;
  category: string;
  title_de: string;
  title_uz: string;
  keywords: string[];
  answer_de: string;
  answer_uz: string;
}

export async function getVoiceKnowledge(): Promise<VoiceKnowledgeEntry[]> {
  return (await api.get<{ entries: VoiceKnowledgeEntry[] }>(BASE)).data.entries;
}

export async function saveVoiceKnowledge(entry: VoiceKnowledgeEntry, isNew: boolean): Promise<VoiceKnowledgeEntry> {
  const response = isNew
    ? await api.post<VoiceKnowledgeEntry>(BASE, entry)
    : await api.put<VoiceKnowledgeEntry>(`${BASE}/${encodeURIComponent(entry.id)}`, entry);
  return response.data;
}

export async function deleteVoiceKnowledge(id: string): Promise<void> {
  await api.delete(`${BASE}/${encodeURIComponent(id)}`);
}
