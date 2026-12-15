/**
 * Promotion permission matrix (Flow 2 §4 / ARCH §6.19) — T-258.
 * Initiate: coordinator+; Approve: school_admin+ (district/platform inherit).
 * Independent roles never see school promotion surfaces.
 */
import type { Role } from "@/lib/auth";

function assertNeverRole(role: never): never {
  throw new Error(`promotion-permissions: unhandled role "${String(role)}"`);
}

export function canInitiatePromotion(role: Role): boolean {
  switch (role) {
    case "platform_admin":
    case "district_admin":
    case "school_admin":
    case "coordinator":
      return true;
    case "teacher":
    case "student":
    case "parent":
    case "independent_teacher":
    case "independent_student":
      return false;
    default:
      return assertNeverRole(role);
  }
}

export function canApprovePromotion(role: Role): boolean {
  switch (role) {
    case "platform_admin":
    case "district_admin":
    case "school_admin":
      return true;
    case "coordinator":
    case "teacher":
    case "student":
    case "parent":
    case "independent_teacher":
    case "independent_student":
      return false;
    default:
      return assertNeverRole(role);
  }
}
