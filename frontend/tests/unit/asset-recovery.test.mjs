import assert from "node:assert/strict";
import { test } from "node:test";
import { runInNewContext } from "node:vm";

import { ASSET_RECOVERY_SCRIPT } from "../../src/components/pwa/asset-recovery-script.ts";

function setup() {
  const listeners = [];
  const timers = [];
  const appended = [];
  const head = { appendChild: (el) => appended.push(el) };
  const document = { head, documentElement: head, createElement: (tag) => ({ tagName: tag.toUpperCase() }) };
  const window = { addEventListener: (name, fn, capture) => listeners.push({ name, fn, capture }) };
  runInNewContext(ASSET_RECOVERY_SCRIPT, { window, document, location: { origin: "https://vizu.test" }, setTimeout: (fn, ms) => timers.push({ fn, ms }) });
  const fire = (target) => listeners[0].fn({ target });
  return { listeners, timers, appended, fire };
}

test("one capturing error listener is installed", () => {
  const { listeners } = setup();
  assert.equal(listeners.length, 1);
  assert.deepEqual([listeners[0].name, listeners[0].capture], ["error", true]);
});

test("a failed build script is requested again, with a retry marker and growing pauses, at most three times", () => {
  const { timers, appended, fire } = setup();
  const failed = { tagName: "SCRIPT", src: "https://vizu.test/_next/static/chunks/app.js?r=1", crossOrigin: "" };
  for (let i = 0; i < 5; i++) fire(failed);
  assert.equal(timers.length, 3);
  assert.deepEqual(timers.map((t) => t.ms), [200, 700, 1600]);
  timers.forEach((t) => t.fn());
  assert.deepEqual(appended.map((a) => a.src), [
    "https://vizu.test/_next/static/chunks/app.js?r=1",
    "https://vizu.test/_next/static/chunks/app.js?r=2",
    "https://vizu.test/_next/static/chunks/app.js?r=3",
  ]);
  assert.ok(appended.every((a) => a.tagName === "SCRIPT" && a.async === true));
});

test("a failed stylesheet is requested again as a stylesheet", () => {
  const { timers, appended, fire } = setup();
  fire({ tagName: "LINK", rel: "stylesheet", href: "https://vizu.test/_next/static/chunks/a.css" });
  timers[0].fn();
  assert.equal(appended[0].tagName, "LINK");
  assert.equal(appended[0].rel, "stylesheet");
  assert.equal(appended[0].href, "https://vizu.test/_next/static/chunks/a.css?r=1");
});

test("other files, other origins, images and non-element errors are left alone", () => {
  const { timers, fire } = setup();
  fire({ tagName: "SCRIPT", src: "https://telegram.org/js/telegram-web-app.js" });
  fire({ tagName: "SCRIPT", src: "https://vizu.test/api/v1/x.js" });
  fire({ tagName: "IMG", src: "https://vizu.test/_next/static/media/a.png" });
  fire({ tagName: "LINK", rel: "preload", href: "https://vizu.test/_next/static/media/a.woff2" });
  fire(null);
  fire({});
  assert.equal(timers.length, 0);
});
