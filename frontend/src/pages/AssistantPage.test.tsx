import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { saveSession } from "../auth";
import { AssistantPage } from "./AssistantPage";


describe("AssistantPage", () => {
  afterEach(cleanup);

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
        if (url.includes("/images/") && url.includes("/content")) {
          return {
            ok: true,
            blob: async () => new Blob(["image"], { type: "image/jpeg" }),
          };
        }
        if (url.includes("/system/readiness")) {
          return {
            ok: true,
            json: async () => ({
              status: "degraded",
              database: true,
              ollama: false,
              text_model: false,
              vision_model: false,
            }),
          };
        }
        if (url.includes("/images?")) {
          return {
            ok: true,
            json: async () => ({
              items: [
                {
                  id: "image-033",
                  external_id: "plantdoc-033",
                  original_label: "Tomato leaf yellow virus",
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
            session_id: "session-1",
            answer: "传感器证据可用，建议继续观察。",
            evidence: {
              status: "sufficient",
              confidence: 0.72,
              audit_version: 1,
              sensor_facts: [{ metric: "air_humidity", mean: 74.2, unit: "%" }],
              vision_facts: [],
              knowledge_citations: [
                { doc_id: "ventilation", section: "花期通风" },
              ],
              farm_events: [],
              risk_facts: [],
              missing_evidence: ["vision"],
              conflicting_evidence: [],
            },
            degraded_tools: [
              {
                tool_name: "analyze_tomato_leaf",
                status: "failed",
                error: "offline",
              },
            ],
            tool_trace: [
              {
                tool_name: "get_sensor_series",
                status: "succeeded",
                duration_ms: 25,
              },
              {
                tool_name: "analyze_tomato_leaf",
                status: "failed",
                duration_ms: 5,
              },
            ],
          }),
        };
      }),
    );
  });

  it("returns a useful partial answer when vision is unavailable", async () => {
    render(
      <MemoryRouter>
        <AssistantPage />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: "开始取证" }));

    expect(
      await screen.findByText("视觉模型暂不可用，已使用其他证据回答"),
    ).toBeInTheDocument();
    expect(screen.getByText("传感器证据可用，建议继续观察。")).toBeInTheDocument();
  });

  it("shows RAG citations and MCP trace in the evidence drawer", async () => {
    render(
      <MemoryRouter>
        <AssistantPage />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: "开始取证" }));
    fireEvent.click(
      await screen.findByRole("button", { name: "打开证据抽屉" }),
    );

    expect(screen.getByText("知识引用")).toBeInTheDocument();
    expect(screen.getByText("MCP 工具轨迹")).toBeInTheDocument();
  });
});
