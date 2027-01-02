// Lets node --test load app modules that use the "@/…" alias and extensionless imports, like the Next build does.
import { registerHooks } from "node:module";

const SRC = new URL("../../src/", import.meta.url).href;

registerHooks({
  resolve(specifier, context, nextResolve) {
    const target = specifier.startsWith("@/") ? SRC + specifier.slice(2) : specifier;
    try {
      return nextResolve(target, context);
    } catch (error) {
      if (!/^(\.|file:)/.test(target)) throw error;
      for (const suffix of [".ts", ".tsx", "/index.ts"]) {
        try {
          return nextResolve(target + suffix, context);
        } catch {}
      }
      throw error;
    }
  },
});
