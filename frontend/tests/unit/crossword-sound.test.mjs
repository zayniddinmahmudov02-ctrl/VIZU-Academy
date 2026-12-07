import assert from "node:assert/strict";
import { test } from "node:test";

import { nextIndex, sameTracks } from "../../src/features/games/crossword/lib/music.ts";
import { DEFAULT_PREFS, RECIPES, SFX_NAMES, audioUnlocked, getPrefs, parsePrefs, playSfx, setPrefs } from "../../src/features/games/crossword/lib/sound.ts";

test("there are ten effects and every one is audible and short", () => {
  assert.equal(SFX_NAMES.length, 10);
  for (const name of SFX_NAMES) {
    const tones = RECIPES[name];
    assert.ok(tones.length >= 1, name);
    for (const t of tones) {
      assert.ok(t.freq >= 100 && t.freq <= 4000, `${name} freq ${t.freq}`);
      assert.ok(t.dur > 0 && t.at >= 0 && t.at + t.dur <= 1.5, `${name} timing`);
      assert.ok((t.gain ?? 0.5) > 0 && (t.gain ?? 0.5) <= 1, `${name} gain`);
    }
  }
});

test("saved choices: defaults, valid JSON, garbage", () => {
  assert.deepEqual(parsePrefs(null), DEFAULT_PREFS);
  assert.deepEqual(parsePrefs(""), DEFAULT_PREFS);
  assert.deepEqual(parsePrefs("{not json"), DEFAULT_PREFS);
  assert.deepEqual(parsePrefs('{"sfx":false,"music":true}'), { sfx: false, music: true });
  assert.deepEqual(parsePrefs('{"sfx":"no","music":0}'), DEFAULT_PREFS);
  assert.deepEqual(parsePrefs("null"), DEFAULT_PREFS);
  assert.deepEqual(parsePrefs('{"music":false}'), { sfx: true, music: false });
});

test("on the server (no window) nothing throws and nothing plays before an interaction", () => {
  assert.equal(audioUnlocked(), false);
  assert.doesNotThrow(() => playSfx("correct", 70));
  assert.doesNotThrow(() => setPrefs({ sfx: false }));
  assert.equal(getPrefs().sfx, false);
  setPrefs({ sfx: true });
});

test("playlist order: in order, loop, single, random never repeats the track", () => {
  assert.equal(nextIndex(0, 0, "order", true), null);
  assert.equal(nextIndex(3, 0, "order", false), 1);
  assert.equal(nextIndex(3, 2, "order", false), null);
  assert.equal(nextIndex(3, 2, "order", true), 0);
  assert.equal(nextIndex(1, 0, "single", true), 0);
  assert.equal(nextIndex(1, 0, "single", false), null);
  for (let i = 0; i < 40; i += 1) {
    const n = nextIndex(4, 2, "random", true, () => i / 40);
    assert.ok(n >= 0 && n < 4 && n !== 2, String(n));
  }
});

test("sameTracks compares by id and url", () => {
  const a = [{ id: "1", title: "A", url: "/a.mp3" }];
  assert.equal(sameTracks(a, [{ id: "1", title: "other", url: "/a.mp3" }]), true);
  assert.equal(sameTracks(a, [{ id: "1", title: "A", url: "/b.mp3" }]), false);
  assert.equal(sameTracks(a, []), false);
});
