import { describe, expect, it } from "vitest";

import { ALL_ROLES, type Role } from "@/lib/auth";
import {
  canApprovePromotion,
  canInitiatePromotion,
} from "@/lib/promotion-permissions";

/** Expected map keyed by Role — TS fails if ALL_ROLES gains a member without an entry. */
const EXPECT_INITIATE = {
  platform_admin: true,
  district_admin: true,
  school_admin: true,
  coordinator: true,
  teacher: false,
  student: false,
  parent: false,
  independent_teacher: false,
  independent_student: false,
} as const satisfies Record<Role, boolean>;

const EXPECT_APPROVE = {
  platform_admin: true,
  district_admin: true,
  school_admin: true,
  coordinator: false,
  teacher: false,
  student: false,
  parent: false,
  independent_teacher: false,
  independent_student: false,
} as const satisfies Record<Role, boolean>;

describe("promotion permissions (T-258 / Rule 14)", () => {
  it.each(ALL_ROLES)("initiate matrix covers %s", (role) => {
    expect(canInitiatePromotion(role)).toBe(EXPECT_INITIATE[role]);
  });

  it.each(ALL_ROLES)("approve matrix covers %s", (role) => {
    expect(canApprovePromotion(role)).toBe(EXPECT_APPROVE[role]);
  });

  it("coordinator can initiate but cannot approve", () => {
    expect(canInitiatePromotion("coordinator")).toBe(true);
    expect(canApprovePromotion("coordinator")).toBe(false);
  });
});
