import { describe, it, expect, vi, beforeEach } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { DistrictSubscriptionClient } from "../DistrictSubscriptionClient";
import { renderWithQuery } from "@/test/helpers/render-admin";

vi.mock("next-intl", () => import("@/test/mocks/next-intl"));
vi.mock("@/hooks/use-client-auth", () => ({
  useClientAuth: () => ({ mounted: true, token: "tok" }),
}));

const mockList = vi.fn();
const mockState = vi.fn();
vi.mock("@/lib/api", () => ({
  subscriptionsApi: {
    listScoped: (...a: unknown[]) => mockList(...a),
    getOwnState: (...a: unknown[]) => mockState(...a),
  },
}));

beforeEach(() => {
  vi.clearAllMocks();
  mockState.mockResolvedValue({
    status: "no_subscription",
    subscriber_type: "district",
    subscriber_id: "dist-1",
  });
});

describe("DistrictSubscriptionClient — four UI states (T-264)", () => {
  it("loading shows heading and skeleton placeholders", () => {
    mockList.mockReturnValue(new Promise(() => {}));
    mockState.mockReturnValue(new Promise(() => {}));
    renderWithQuery(<DistrictSubscriptionClient />);
    expect(screen.getByRole("heading", { level: 1 })).toBeInTheDocument();
    expect(document.querySelector("[aria-hidden='true']")).toBeTruthy();
  });

  it("error state", async () => {
    mockList.mockRejectedValue(new Error("x"));
    renderWithQuery(<DistrictSubscriptionClient />);
    await waitFor(() => expect(screen.getByText("error")).toBeInTheDocument());
  });

  it("empty state", async () => {
    mockList.mockResolvedValue([]);
    renderWithQuery(<DistrictSubscriptionClient />);
    await waitFor(() => expect(screen.getByText("empty.title")).toBeInTheDocument());
  });

  it("success lists tiers and opens Coming soon without a write", async () => {
    const user = userEvent.setup();
    mockList.mockResolvedValue([
      {
        id: "tier-d1",
        name: "District Basic",
        slug: "district-basic",
        description: null,
        applies_to: "district",
        pricing_monthly_pkr: 8000,
        caps: {},
        is_active: true,
        created_at: "2026-01-01T00:00:00Z",
      },
    ]);
    renderWithQuery(<DistrictSubscriptionClient />);
    await waitFor(() => expect(screen.getByText("District Basic")).toBeInTheDocument());
    expect(screen.getByText("state_none")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "upgrade" }));
    expect(screen.getByText("modal.title")).toBeInTheDocument();
  });
});
