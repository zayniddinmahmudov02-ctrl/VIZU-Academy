import assert from "node:assert/strict";
import { test } from "node:test";

import { isPlayHiddenPath } from "../../src/features/mobile-app/utils/play-build.ts";

test("purchase and VC-shop pages are hidden in the Google Play build", () => {
  for (const p of ["/purchases", "/purchases/video-courses?offer=A1", "/vizu-pay", "/angebote", "/coin-shop", "/wallet", "/wallet/withdraw", "/my-products"]) {
    assert.equal(isPlayHiddenPath(p), true, p);
  }
});

test("learning pages stay open", () => {
  for (const p of ["/dashboard", "/kurse", "/kurse/a1", "/lektion/1", "/weg/abc", "/vorbereitung/goethe-a1", "/e-books", "/medien", "/settings", "/", "", null, undefined]) {
    assert.equal(isPlayHiddenPath(p), false, String(p));
  }
});
