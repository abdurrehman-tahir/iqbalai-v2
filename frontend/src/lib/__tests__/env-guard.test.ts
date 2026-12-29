import { describe, it, expect, vi } from "vitest";

import { assertAuthEnv, DEPLOY_CRITICAL_AUTH_ENV_VARS } from "../env-guard";

const FULL_ENV = {
  NEXT_PUBLIC_APP_URL: "https://iqbalai.pk",
};

describe("assertAuthEnv", () => {
  it("throws in production when a deploy-critical var is missing", () => {
    expect(() => assertAuthEnv("production", {})).toThrow(/NEXT_PUBLIC_APP_URL/);
  });

  it("throws in production when all vars are missing", () => {
    expect(() => assertAuthEnv("production", {})).toThrow(/production/i);
  });

  it("does not throw in production when every var is set", () => {
    expect(() => assertAuthEnv("production", FULL_ENV)).not.toThrow();
  });

  it("warns (does not throw) in dev when vars are missing", () => {
    const warn = vi.fn();
    expect(() => assertAuthEnv("development", {}, warn)).not.toThrow();
    expect(warn).toHaveBeenCalledOnce();
    expect(warn.mock.calls[0]?.[0]).toMatch(/localhost/i);
  });

  it("does not warn in dev when every var is set", () => {
    const warn = vi.fn();
    assertAuthEnv("development", FULL_ENV, warn);
    expect(warn).not.toHaveBeenCalled();
  });

  it("DEPLOY_CRITICAL_AUTH_ENV_VARS lists the app URL", () => {
    expect(DEPLOY_CRITICAL_AUTH_ENV_VARS).toEqual(["NEXT_PUBLIC_APP_URL"]);
  });
});