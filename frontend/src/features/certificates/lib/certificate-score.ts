// Pure helpers for certificate cards (student "Zertifikate" + admin "Zertifikate"); no imports so unit tests can load it directly.

export interface CertificateScore {
  score: number | null;
  /** set when `score` is points out of this maximum (Multilevel Modelltest: the final average out of 75); absent = a percentage */
  score_max?: number | null;
}

/** "52 / 75" for points, "84%" for a percentage, "—" without a score. */
export function certificateScoreText(c: CertificateScore): string {
  if (c.score === null || c.score === undefined) return "—";
  return c.score_max ? `${c.score} / ${c.score_max}` : `${c.score}%`;
}
