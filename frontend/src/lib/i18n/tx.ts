/** Admin and teacher panel texts: tx("German source", ...values). The German text is the key; uz / ru / en / tr live in
 * ./panel. A missing translation shows the German source. AdminShell / TeacherShell remount on a language change, so
 * the texts are read again. Values fill {0}, {1}, …; React elements as values give React nodes back. */

import { createElement, Fragment, isValidElement, type ReactNode } from "react";

import { useLanguageStore } from "@/store/language-store";
import { panelDictionary } from "./panel";
import { fillTemplate, translatePanel } from "./panel-text";

type Plain = string | number | boolean | null | undefined;

export function tx(source: string): string;
export function tx(source: string, ...values: Plain[]): string;
export function tx(source: string, ...values: unknown[]): ReactNode;
export function tx(source: string, ...values: unknown[]): ReactNode {
  const text = translatePanel(panelDictionary, useLanguageStore.getState().language, source);
  if (!values.length) return text;
  if (!values.some((value) => isValidElement(value) || Array.isArray(value))) return fillTemplate(text, values);
  return text.split(/(\{\d+\})/).map((part, index) => {
    const slot = /^\{(\d+)\}$/.exec(part);
    return createElement(Fragment, { key: index }, slot ? (values[Number(slot[1])] as ReactNode) : part);
  });
}
