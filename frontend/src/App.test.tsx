import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import { saveSession } from "./auth";
import { EvidencePage } from "./pages/EvidencePage";
import "./styles.css";


describe("EvidencePage", () => {
  it("shows missing evidence instead of a numeric guess", () => {
    render(
      <EvidencePage
        evidence={{
          status: "insufficient_evidence",
          missing_evidence: ["soil_moisture"],
        }}
      />,
    );

    expect(screen.getByText("缺少土壤含水率证据")).toBeInTheDocument();
    expect(screen.queryByText("0%")).not.toBeInTheDocument();
  });
});


describe("TomatoTrace application shell", () => {
  beforeEach(() => {
    saveSession({
      token: "test-token",
      user: {
        id: "user-admin",
        username: "admin",
        display_name: "温室管理员",
        role: "admin",
      },
    });
  });

  it("uses the Forest Canopy shell and course-facing navigation", () => {
    const { container } = render(
      <MemoryRouter initialEntries={["/admin"]}>
        <App />
      </MemoryRouter>,
    );

    expect(container.querySelector(".tomato-app")).toHaveAttribute(
      "data-theme",
      "forest-canopy",
    );
    expect(getComputedStyle(document.body).fontFamily).toContain("Times New Roman");
    expect(screen.getByRole("link", { name: "图像库" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "证据与处理" })).toBeInTheDocument();
  });
  it('keeps the selected zone and stage in sync with dashboard readings', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({items: []}) })));
    try {
      const { container } = render(<MemoryRouter initialEntries={['/admin']}><App /></MemoryRouter>);
      fireEvent.click(await within(container).findByRole('button', {name: /西棚南区/}));
      const context = container.querySelector('.topbar-context');
      expect(context).toHaveTextContent('西棚');
      expect(context).toHaveTextContent('南区');
      expect(context).toHaveTextContent('结果期');
      expect(fetch).toHaveBeenCalledWith(expect.stringContaining('/zones/zone-west-south/sensor-summary'), expect.anything());
    } finally {
      vi.unstubAllGlobals();
    }
  });
});

