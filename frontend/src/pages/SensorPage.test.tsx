import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { saveSession } from "../auth";
import { SensorPage } from "./SensorPage";


describe("SensorPage", () => {
  beforeEach(() => {
    saveSession({
      token: "test-token",
      user: {
        id: "user-observer",
        username: "observer",
        display_name: "巡检员",
        role: "observer",
      },
    });
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("sensor-summary")) {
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
                  min: 59.46,
                  max: 80.78,
                  latest_observed_at: "2026-11-01T23:55:00+08:00",
                },
              ],
            }),
          };
        }
        return {
          ok: true,
          json: async () => ({
            zone_id: "zone-east-north",
            metric: "air_humidity",
            items: [
              {
                observed_at: "2026-11-01T12:00:00+08:00",
                value: 74.221,
                unit: "%",
                quality_flag: "valid",
                source_type: "mock",
              },
            ],
          }),
        };
      }),
    );
  });

  it("shows a readable numeric ledger beside the chart", async () => {
    render(<SensorPage />);

    const ledger = await screen.findByTestId("sensor-ledger");
    expect(within(ledger).getAllByText("74.221").length).toBeGreaterThanOrEqual(1);
    expect(within(ledger).getByText("59.46")).toBeInTheDocument();
    expect(within(ledger).getByText("80.78")).toBeInTheDocument();
    const calls = vi.mocked(fetch).mock.calls.map(([url]) => new URL(String(url), 'http://localhost'));
    const days = calls.filter(url => url.pathname.endsWith('sensor-series'));
    const summary = calls.find(url => url.pathname.endsWith('sensor-summary'))!;
    expect(days).toHaveLength(2);
    expect(summary.searchParams.get('start')).toBe(days[0].searchParams.get('start'));
    expect(summary.searchParams.get('end')).toBe(days[1].searchParams.get('end'));
    expect(Date.parse(days[1].searchParams.get('start')!) - Date.parse(days[0].searchParams.get('end')!)).toBe(300000);
  });
});
