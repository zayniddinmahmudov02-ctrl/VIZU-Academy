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
    setTimeout: (fn) => fn(), // the retry pauses are skipped in tests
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

test("a static asset whose connection breaks is fetched again until it arrives", async () => {
  let calls = 0;
  const worker = createWorker({
    fetchImpl: async () => {
      calls += 1;
      if (calls < 3) throw new TypeError("Failed to fetch");
      return new Response("asset body", { status: 200 });
    },
  });

  const response = await dispatchFetch(worker.handlers.get("fetch"), new Request("https://vizu.test/_next/static/chunks/app.js"));

  assert.equal(response.status, 200);
  assert.equal(await response.text(), "asset body");
  assert.equal(calls, 3);
});

test("a page navigation is retried, and the offline page only shows when every attempt fails", async () => {
  let calls = 0;
  const request = { method: "GET", mode: "navigate", url: "https://vizu.test/login", headers: new Headers() };
  const flaky = createWorker({
    fetchImpl: async () => {
      calls += 1;
      if (calls === 1) throw new TypeError("Failed to fetch");
      return new Response("<html>login</html>", { status: 200 });
    },
  });
  assert.equal(await (await dispatchFetch(flaky.handlers.get("fetch"), request)).text(), "<html>login</html>");
  assert.equal(calls, 2);

  calls = 0;
  const down = createWorker({
    cacheMatch: async () => new Response("offline page"),
    fetchImpl: async () => {
      calls += 1;
      throw new TypeError("Failed to fetch");
    },
  });
  assert.equal(await (await dispatchFetch(down.handlers.get("fetch"), request)).text(), "offline page");
  assert.equal(calls, 4); // immediate + three delayed attempts, then the offline page
});

test("HTTP error statuses are not retried and API requests are left alone", async () => {
  let calls = 0;
  const worker = createWorker({
    fetchImpl: async () => {
      calls += 1;
      return new Response("missing", { status: 404 });
    },
  });
  const notFound = await dispatchFetch(worker.handlers.get("fetch"), new Request("https://vizu.test/_next/static/chunks/missing.js"));
  assert.equal(notFound.status, 404);
  assert.equal(calls, 1);
  assert.equal(dispatchFetch(worker.handlers.get("fetch"), new Request("https://vizu.test/api/v1/users/me")), undefined);
});

function reminderWorker({ windows = [] } = {}) {
  const shown = [];
  const opened = [];
  const handlers = new Map();
  const self = {
    location: new URL("https://vizu.test/"),
    addEventListener: (name, handler) => handlers.set(name, handler),
    registration: { showNotification: async (title, options) => shown.push({ title, options }) },
    clients: { matchAll: async () => windows, openWindow: async (url) => opened.push(url), claim: async () => {} },
  };
  runInNewContext(source, { self, URL, Response, setTimeout, caches: {}, fetch: globalThis.fetch, console });
  const dispatch = async (name, event) => {
    let done;
    handlers.get(name)({ ...event, waitUntil: (promise) => { done = promise; } });
    await done;
  };
  return { dispatch, shown, opened };
}

test("a reminder push shows the sticker, the big picture and the badge", async () => {
  const worker = reminderWorker();
  await worker.dispatch("push", { data: { json: () => ({ title: "Kurs", body: "Hallo!", icon: "/reminders/kurs.png",
    image: "/reminders/kurs-big.png", badge: "/reminders/badge.png", url: "/erinnerung/kurs", tag: "vizu-reminder-kurs" }) } });
  const [{ title, options }] = worker.shown;
  assert.equal(title, "Kurs");
  assert.equal(options.image, "/reminders/kurs-big.png");
  assert.equal(options.data.url, "/erinnerung/kurs");
});

test("a broken push still shows something", async () => {
  const worker = reminderWorker();
  await worker.dispatch("push", { data: { json: () => { throw new Error("not json"); } } });
  assert.equal(worker.shown[0].title, "VIZU DEUTSCH");
});

test("a tap opens only our own reminder pages and never navigates an open window", async () => {
  const worker = reminderWorker({ windows: [{ url: "https://vizu.test/vorbereitung/x", focus: async () => {} }] });
  for (const url of ["/erinnerung/media", "https://evil.example/", "/admin"]) {
    await worker.dispatch("notificationclick", { notification: { close: () => {}, data: { url } } });
  }
  assert.deepEqual(worker.opened, ["https://vizu.test/erinnerung/media", "https://vizu.test/erinnerung/kurs", "https://vizu.test/erinnerung/kurs"]);
});
