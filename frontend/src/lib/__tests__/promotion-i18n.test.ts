import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

const ROOT = join(__dirname, "../../../messages");

function loadLocale(locale: string): Record<string, unknown> {
  return JSON.parse(
    readFileSync(join(ROOT, locale, "common.json"), "utf8"),
  ) as Record<string, unknown>;
}

function dig(obj: Record<string, unknown>, path: string): unknown {
  return path.split(".").reduce<unknown>((acc, key) => {
    if (acc && typeof acc === "object" && key in (acc as object)) {
      return (acc as Record<string, unknown>)[key];
    }
    return undefined;
  }, obj);
}

describe("promotion i18n key parity (T-258)", () => {
  const keys = [
    "school_admin.promotions.approve",
    "school_admin.promotions.title",
    "coordinator.grade_detail.promote.open_button",
    "coordinator.grade_detail.promote.submit",
  ];

  it.each(["en", "ur", "sd", "ps"] as const)("%s has Promote/Approve keys", (locale) => {
    const data = loadLocale(locale);
    for (const key of keys) {
      const value = dig(data, key);
      expect(typeof value, key).toBe("string");
      expect(String(value).length).toBeGreaterThan(0);
    }
  });

  it("ur Promote/Approve strings are present (spot-check)", () => {
    const ur = loadLocale("ur");
    const approve = dig(ur, "school_admin.promotions.approve");
    const promote = dig(ur, "coordinator.grade_detail.promote.open_button");
    // May be __TODO__ English until native translation PR; must exist.
    expect(String(approve)).toMatch(/Approve|__TODO__/);
    expect(String(promote)).toMatch(/Promote|__TODO__/);
  });
});
