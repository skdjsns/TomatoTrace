import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { saveSession } from "../auth";
import { ImagePage } from "./ImagePage";


describe("ImagePage", () => {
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
        if (String(input).includes("/content")) {
          return {
            ok: true,
            blob: async () => new Blob(["image"], { type: "image/jpeg" }),
          };
        }
        return {
          ok: true,
          json: async () => ({
            items: [
              {
                id: "image-033",
                external_id: "plantdoc-033",
                storage_path: "data/raw/plantdoc/images/example.jpg",
                captured_at: "2026-10-20T10:00:00+08:00",
                original_label: "Tomato leaf yellow virus",
                caption: "叶片黄化观察",
                license: "CC BY 4.0",
                source_url: "https://example.test/image.jpg",
                source_version: "test-tree",
                source_type: "public",
                confidence: 0.7,
                vision_status: "succeeded",
                vision_observation: ["叶片出现黄化", "叶片出现黄化。"],
                vision_limitations:
                  "仅作辅助观察；仅作辅助观察。；仅凭观察无法确定病因",
              },
            ],
            page: 1,
            page_size: 20,
            total: 1,
            pages: 1,
          }),
        };
      }),
    );
  });

  it("opens full image details when a thumbnail is activated", async () => {
    render(<ImagePage />);

    fireEvent.click(
      await screen.findByRole("button", {
        name: /查看图像 plantdoc-033/i,
      }),
    );

    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText("图像来源与视觉证据")).toBeInTheDocument();
    expect(screen.getByText("CC BY 4.0")).toBeInTheDocument();
    expect(screen.getAllByText("叶片出现黄化")).toHaveLength(1);
    expect(
      screen.getByRole("link", { name: /打开图像来源/i }),
    ).toBeInTheDocument();
    expect(screen.getByText("test-tree")).toBeInTheDocument();
    expect(screen.getAllByText("仅作辅助观察")).toHaveLength(1);
    expect(screen.getByText("仅凭观察无法确定病因")).toBeInTheDocument();
  });
});
