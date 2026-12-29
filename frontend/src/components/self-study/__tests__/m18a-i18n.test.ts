/**
 * T-276 — M-18a self-study persist + due-card strings exist in en/ur/sd/ps.
 */
import { describe, expect, it } from "vitest";
import en from "../../../../messages/en/common.json";
import ur from "../../../../messages/ur/common.json";
import sd from "../../../../messages/sd/common.json";
import ps from "../../../../messages/ps/common.json";

type Tree = { [k: string]: string | Tree };

const LOCALES: Record<string, Tree> = { en, ur, sd, ps } as unknown as Record<string, Tree>;

const KEYS = [
  "self_study.session.ask_saving",
  "self_study.session.ask_error",
  "self_study.session.ask_empty",
  "self_study.session.ask_empty_state",
  "self_study.session.due_at",
];

function at(tree: Tree, path: string): string | Tree | undefined {
  return path
    .split(".")
    .reduce<string | Tree | undefined>(
      (node, key) => (node && typeof node === "object" ? node[key] : undefined),
      tree
    );
}

describe("M-18a i18n keys (T-276)", () => {
  it.each(Object.keys(LOCALES))("%s has persist + due_at keys", (locale) => {
    const tree = LOCALES[locale];
    for (const key of KEYS) {
      const value = at(tree, key);
      expect(typeof value, `${locale} missing ${key}`).toBe("string");
      expect(String(value).length).toBeGreaterThan(0);
      expect(String(value)).not.toMatch(/^__TODO__/);
    }
    expect(String(at(tree, "self_study.session.due_at"))).toContain("{when}");
  });
});
