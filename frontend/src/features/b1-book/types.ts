/** Layout of an A1 / A2 / B1 / B2 book-page lesson (backend: GET /api/v1/b1-book/{lessonId}/layout). Coordinates are px of a page image that is
 * `page_size.w` wide; the components convert them to %. It carries no answer keys. */
export interface B1Rect { x: number; y: number; w: number; h: number }

export type B1Cell =
  | { id: string; type: "text" | "gap"; rect: B1Rect; hint?: string } // hint: the blank's printed number, e.g. "(2)"
  | { id: string; type: "tf"; options: Record<"R" | "F", B1Rect>; labels?: Record<string, string> }
  | { id: string; type: "choice"; options: Partial<Record<"a" | "b" | "c" | "d", B1Rect>>; labels?: Record<string, string> };

/** A question added under the book pages (no key here). `gap` text holds one "___". */
export type B1QuizItem =
  | { id: string; type: "tf" | "gap"; text: string }
  | { id: string; type: "choice"; text: string; options: Partial<Record<"a" | "b" | "c" | "d", string>> };

export type B1Block =
  | { type: "page"; page: number; cells: B1Cell[] }
  | { type: "quiz"; id: string; title: string; items: B1QuizItem[] }
  | { type: "crop"; page: number; rect: B1Rect }
  | { type: "audio"; file: string }
  | { type: "learned"; id: string; label: string }
  | { type: "notes"; id: string }
  | { type: "submit"; section: "lesen" | "hoeren" | "grammatik" | "wiederholung"; task?: string; cells?: string[] }
  | { type: "response"; id: string; kind: "writing" | "speaking"; title: string; voice?: boolean; model?: B1Block[] };

export type B1SectionItem =
  | { layout: "stack"; blocks: B1Block[] }
  | { layout: "side"; head?: B1Block[]; left: B1Block[]; right: B1Block[] };

export type B1SectionKey = "video" | "wortschatz" | "frage" | "grammatik" | "lesen" | "hoeren" | "schreiben" | "sprechen" | "natijalar" | "wiederholung";

export interface B1Layout {
  lesson: number;
  level: "A1" | "A2" | "B1" | "B2";
  title: string;
  cover_page: number;
  first_page: number;
  last_page: number;
  page_size: { w: number; h: number };
  sections: Partial<Record<B1SectionKey, B1SectionItem[]>>;
}

/** What the server knows about the caller's work in a lesson (GET /api/v1/b1-book/{lessonId}/state). `cells` (right / wrong) only exist for a
 * handed-in closed section whose key the owner confirmed. */
export interface B1ClosedState { submitted: boolean; graded: boolean; total?: number; correct?: number; cells?: Record<string, boolean> }
export interface B1TaskState { kind: "writing" | "speaking"; id: string; submitted: boolean; ai?: boolean; max_attempts?: number; max_seconds?: number }
export interface B1State {
  answers: Record<string, string>;
  closed: Partial<Record<string, B1ClosedState>>;
  tasks: Record<string, B1TaskState>;
}
