import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SchoolSubscriptionClient } from "../SchoolSubscriptionClient";
import { renderWithQuery } from "@/test/helpers/render-admin";

vi.mock("next-intl", () => import("@/test/mocks/next-intl"));
vi.mock("@/hooks/use-client-auth", () => ({
  useClientAuth: () => ({ mounted: true, token: "tok" }),
}));

const mockList = vi.fn();
const mockState = vi.fn();
const mockUpgrade = vi.fn();
vi.mock("@/lib/api", () => ({
  subscriptionsApi: {
    listScoped: (...a: unknown[]) => mockList(...a),
    getOwnState: (...a: unknown[]) => mockState(...a),
    attemptUpgrade: (...a: unknown[]) => mockUpgrade(...a),
  },
  ApiError: class ApiError extends Error {
    code: string;
    constructor(code: string) {
      super(code);
      this.code = code;
    }
  },
}));

const TIER = {
  id: "tier-s1",
  name: "School Basic",
  slug: "school-basic",
  description: null,
  applies_to: "school",
  pricing_monthly_pkr: 4000,
  caps: {},
  is_active: true,
  created_at: "2026-01-01T00:00:00Z",
};

beforeEach(() => {
  vi.clearAllMocks();
  mockUpgrade.mockResolvedValue({ coming_soon: true, upgrade_allowed: true });
  mockState.mockResolvedValue({
    status: "no_subscription",
    subscriber_type: "school",
    subscriber_id: "sch-1",
    upgrade_allowed: true,
    inherited_from_district: false,
  });
});

describe("SchoolSubscriptionClient — four UI states + Q1 hide (T-265)", () => {
  it("loading shows heading and skeleton placeholders", () => {
    mockList.mockReturnValue(new Promise(() => {}));
    mockState.mockReturnValue(new Promise(() => {}));
    renderWithQuery(<SchoolSubscriptionClient />);
    expect(screen.getByRole("heading", { level: 1 })).toBeInTheDocument();
    expect(document.querySelector("[aria-hidden='true']")).toBeTruthy();
  });

  it("error state", async () => {
    mockList.mockRejectedValue(new Error("x"));
    renderWithQuery(<SchoolSubscriptionClient />);
    await waitFor(() => expect(screen.getByText("error")).toBeInTheDocument());
  });

  it("empty state", async () => {
    mockList.mockResolvedValue([]);
    renderWithQuery(<SchoolSubscriptionClient />);
    await waitFor(() => expect(screen.getByText("empty.title")).toBeInTheDocument());
  });

  it("success lists tiers and opens Coming soon after placeholder upgrade", async () => {
    const user = userEvent.setup();
    mockList.mockResolvedValue([TIER]);
    renderWithQuery(<SchoolSubscriptionClient />);
    await waitFor(() => expect(screen.getByText("School Basic")).toBeInTheDocument());
    await user.click(screen.getByRole("button", { name: "upgrade" }));
    await waitFor(() => expect(mockUpgrade).toHaveBeenCalled());
    expect(screen.getByText("modal.title")).toBeInTheDocument();
  });

  it("hides Upgrade when the district subscription is inherited", async () => {
    mockList.mockResolvedValue([TIER]);
    mockState.mockResolvedValue({
      status: "no_subscription",
      subscriber_type: "school",
      subscriber_id: "sch-1",
      upgrade_allowed: false,
      inherited_from_district: true,
    });
    renderWithQuery(<SchoolSubscriptionClient />);
    await waitFor(() => expect(screen.getByText("School Basic")).toBeInTheDocument());
    expect(screen.queryByRole("button", { name: "upgrade" })).not.toBeInTheDocument();
    expect(screen.getByText("inherited")).toBeInTheDocument();
  });
});
