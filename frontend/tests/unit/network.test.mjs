// node --test tests/unit  (Node >= 22.18 runs the .ts modules directly)
import assert from "node:assert/strict";
import { test } from "node:test";

import { apiBaseUrl, isInvalidRefreshTokenStatus, refreshFailureResult, retryDelay } from "../../src/lib/network.ts";

const page = (url) => new URL(url);

test("a www page calls its own origin, every other page the configured address", () => {
  const api = "https://vizu-deutsch.com";
  assert.equal(apiBaseUrl(api, page("https://www.vizu-deutsch.com/dashboard")), "https://www.vizu-deutsch.com");
  assert.equal(apiBaseUrl(api, page("https://vizu-deutsch.com/dashboard")), api);
  assert.equal(apiBaseUrl(api, page("https://evil-www.vizu-deutsch.com/")), api);
  assert.equal(apiBaseUrl(api, page("http://www.vizu-deutsch.com/")), api);
  assert.equal(apiBaseUrl(api), api); // server rendering
  assert.equal(apiBaseUrl("http://127.0.0.1:8000", page("http://localhost:3000/")), "http://127.0.0.1:8000");
});

test("only unanswered GETs and repeatable calls are sent again", () => {
  const failed = (config, extra = {}) => ({ code: "ERR_NETWORK", config, ...extra });
  assert.equal(retryDelay(failed({ method: "get" })), 700);
  assert.equal(retryDelay(failed({ method: "get", networkAttempts: 1 })), null);
  assert.equal(retryDelay(failed({ method: "post" })), null);
  assert.equal(retryDelay(failed({ method: "post", safeToRepeat: true })), 700);
  assert.equal(retryDelay(failed({ method: "post", safeToRepeat: true, networkAttempts: 1 })), 2500);
  assert.equal(retryDelay(failed({ method: "post", safeToRepeat: true, networkAttempts: 2 })), null);
  assert.equal(retryDelay(failed({ method: "get" }, { response: { status: 500 } })), null); // the server answered
  assert.equal(retryDelay(failed({ method: "get" }, { code: "ERR_CANCELED" })), null);
  assert.equal(retryDelay({ code: "ERR_NETWORK" }), null);
});

test("only a 401 refresh response means the refresh token was rejected", () => {
  assert.equal(isInvalidRefreshTokenStatus(401), true);
  assert.equal(isInvalidRefreshTokenStatus(400), false);
  assert.equal(isInvalidRefreshTokenStatus(403), false);
  assert.equal(isInvalidRefreshTokenStatus(503), false);
  assert.equal(isInvalidRefreshTokenStatus(undefined), false);
});

test("refresh failures clear authentication only after an explicit 401", () => {
  const unauthorized = { response: { status: 401 } };
  assert.equal(refreshFailureResult(unauthorized, 401), null);

  const failures = [
    [new Error("network error"), undefined],
    [Object.assign(new Error("timeout"), { code: "ECONNABORTED" }), undefined],
    [{ response: { status: 400 } }, 400],
    [{ response: { status: 403 } }, 403],
    [{ response: { status: 500 } }, 500],
    [{ response: { status: 503 } }, 503],
  ];

  for (const [error, status] of failures) {
    assert.throws(() => refreshFailureResult(error, status), (actual) => actual === error);
  }
});
