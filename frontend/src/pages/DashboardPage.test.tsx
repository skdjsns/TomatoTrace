import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DashboardPage } from "./DashboardPage";


describe("DashboardPage", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/greenhouses")) {
          return {
            ok: true,
            json: async () => ({
              items: [
                {
                  id: "gh-east",
                  greenhouse_code: "east",
                  name: "东棚",
                  location_label: "教学温室东区",
                  source_type: "mock",
                  zone_count: 2,
                },
              ],
              page: 1,
              page_size: 20,
              total: 1,
              pages: 1,
            }),
          };
        }
        return {
          ok: true,
          json: async () => ({
            zone_id: "zone-east-north",
            items: [
              {
                metric: "air_humidity",
                unit: "%",
                total_count: 4032,
                valid_count: 4032,
                missing_count: 0,
                offline_count: 0,
                outlier_count: 0,
                conflict_count: 0,
                mean: 74.221,
                min: 59.28,
                max: 94.98,
                latest_observed_at: "2026-11-01T23:55:00+08:00",
              },
            ],
          }),
        };
      }),
    );
  });

  it("renders the sensor summary fields returned by the API", async () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText("74.221")).toBeInTheDocument();
    expect(screen.getByText("有效 4032 / 4032")).toBeInTheDocument();
  });
});
