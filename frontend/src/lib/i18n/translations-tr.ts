import { tr1 } from "./tr/part1";
import { tr2 } from "./tr/part2";
import { tr3 } from "./tr/part3";
import { tr4 } from "./tr/part4";
import { tr5 } from "./tr/part5";
import { tr6 } from "./tr/part6";
import { tr7 } from "./tr/part7";
import { tr8 } from "./tr/part8";
import { tr9 } from "./tr/part9";

/** Turkish interface texts: namespace -> key -> text. Keys mirror translations.ts (uz / de); a missing entry falls
 * back to English (use-translation.ts). Coverage is checked by tests/unit/i18n-extra.test.mjs. */
export const trTranslations: Record<string, Record<string, string>> = Object.assign(
  {},
  ...[tr1, tr2, tr3, tr4, tr5, tr6, tr7, tr8, tr9],
);
