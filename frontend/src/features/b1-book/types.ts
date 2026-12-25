/** Layout of a B1 book-page lesson (backend: GET /api/v1/b1-book/{lessonId}/layout). Coordinates are px of a page image that is
 * `page_size.w` wide; the components convert them to %. It carries no answer keys. */
export interface B1Rect { x: number; y: number; w: number; h: number }

export type B1Cell =
  | { id: string; type: "text" | "gap"; rect: B1Rect }
  | { id: string; type: "tf"; options: Record<"R" | "F", B1Rect> };

export type B1Block =
  | { type: "page"; page: number; cells: B1Cell[] }
  | { type: "crop"; page: number; rect: B1Rect }
  | { type: "audio"; file: string }
  | { type: "learned"; id: string; label: string }
  | { type: "response"; id: string; kind: "writing" | "speaking"; title: string; voice?: boolean; model?: B1Block[] };

export type B1SectionItem =
  | { layout: "stack"; blocks: B1Block[] }
  | { layout: "side"; head?: B1Block[]; left: B1Block[]; right: B1Block[] };

export type B1SectionKey = "video" | "wortschatz" | "frage" | "grammatik" | "lesen" | "hoeren" | "schreiben" | "sprechen" | "natijalar";

export interface B1Layout {
  lesson: number;
  level: "B1";
  title: string;
  cover_page: number;
  first_page: number;
  last_page: number;
  page_size: { w: number; h: number };
  sections: Partial<Record<B1SectionKey, B1SectionItem[]>>;
}
