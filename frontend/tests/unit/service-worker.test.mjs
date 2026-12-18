import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { runInNewContext } from "node:vm";

const source = readFileSync(new URL("../../public/sw.js", import.meta.url), "utf8");

function createWorker({ cacheMatch, cacheAdd, fetchImpl } = {}) {
  const handlers = new Map();
  const warnings = [];
  let skipWaitingCalled = false;
  const cache = {
    add: cacheAdd ?? (async () => {}),
    put: async () => {},
  };
  const self = {
    location: new URL("https://vizu.test/"),
    skipWaiting: async () => {
      skipWaitingCalled = true;
    },
    clients: { claim: async () => {} },
    addEventListener: (name, handler) => handlers.set(name, handler),
  };

  runInNewContext(source, {
    self,
    caches: {
      match: cacheMatch ?? (async () => undefined),
      open: async () => cache,
      keys: async () => [],
      delete: async () => true,
    },
    Response,
    URL,
    fetch: fetchImpl ?? globalThis.fetch,
    console: {
      warn: (...args) => warnings.push(args),
      error: (...args) => warnings.push(args),
    },
  });

  return {
    handlers,
    warnings,
    wasSkipWaitingCalled: () => skipWaitingCalled,
  };
}

function dispatchFetch(handler, request) {
  let responsePromise;
  handler({
    request,
    respondWith: (response) => {
      responsePromise = Promise.resolve(response);
    },
  });
  return responsePromise;
}

test("a cache read failure still serves a successful static network response", async () => {
  const worker = createWorker({
    cacheMatch: async () => {
      throw new Error("cache unavailable");
    },
    fetchImpl: async () => new Response("asset body", { status: 200 }),
  });

  const response = await dispatchFetch(
    worker.handlers.get("fetch"),
    new Request("https://vizu.test/_next/static/chunks/app.js"),
  );

  assert.equal(response.status, 200);
  assert.equal(await response.text(), "asset body");
  assert.equal(worker.warnings.length, 1);
});

test("a failed offline cache lookup resolves to a valid error response", async () => {
  const worker = createWorker({
    cacheMatch: async () => {
      throw new Error("cache unavailable");
    },
    fetchImpl: async () => {
      throw new Error("network unavailable");
    },
  });
  const request = {
    method: "GET",
    mode: "navigate",
    url: "https://vizu.test/login",
    headers: new Headers(),
  };

  const response = await dispatchFetch(worker.handlers.get("fetch"), request);

  assert.ok(response instanceof Response);
  assert.equal(response.type, "error");
  assert.equal(worker.warnings.length, 1);
});

test("the worker does not activate when the offline page cannot be precached", async () => {
  const worker = createWorker({
    cacheAdd: async () => {
      throw new Error("offline precache failed");
    },
  });
  let installPromise;
  worker.handlers.get("install")({
    waitUntil: (promise) => {
      installPromise = promise;
    },
  });

  await assert.rejects(installPromise, /offline precache failed/);
  assert.equal(worker.wasSkipWaitingCalled(), false);
});
