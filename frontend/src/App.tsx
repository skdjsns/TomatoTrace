import { useState } from "react";
import { ZONES, ZoneContext, useZone } from "./zone";
import {
  Activity,
  Bot,
  ClipboardCheck,
  Database,
  Image as ImageIcon,
  LayoutDashboard,
  Leaf,
  LogOut,
} from "lucide-react";
import { Navigate, NavLink, Outlet, Route, Routes, useNavigate } from "react-router-dom";

import { clearSession, getSession } from "./auth";
import { ActionPage } from "./pages/ActionPage";
import { AssistantPage } from "./pages/AssistantPage";
import { DashboardPage } from "./pages/DashboardPage";
import { EvidencePage } from "./pages/EvidencePage";
import { ImagePage } from "./pages/ImagePage";
import { ImportPage } from "./pages/ImportPage";
import { LoginPage } from "./pages/LoginPage";
import { SensorPage } from "./pages/SensorPage";

const navItems = [
  ["/admin", "总览", LayoutDashboard],
  ["/admin/sensors", "传感器", Activity],
  ["/admin/images", "图像库", ImageIcon],
  ["/admin/actions", "证据与处理", ClipboardCheck],
  ["/admin/imports", "数据治理", Database],
  ["/assistant", "棚知 AI", Bot],
] as const;

function ProtectedLayout() {
  const {zone} = useZone();
  const navigate = useNavigate();
  const session = getSession();
  if (!session) return <Navigate to="/login" replace />;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="wordmark">
          <span className="wordmark-mark"><Leaf size={18} /></span>
          <span className="wordmark-copy">
            <strong>TomatoTrace</strong>
            <small>棚知 · 温室决策工作台</small>
          </span>
        </div>
        <div className="topbar-context">
          <span>{zone.name.slice(0, 2)}</span>
          <strong>{zone.name.slice(2)} · {zone.stage}</strong>
          <small>快照 2026-11-01 23:55</small>
        </div>
        <div className="topbar-actions">
          <span className="live-pill">本地离线</span>
          <span className="user-chip">
            {session.user.display_name}
            <small>{session.user.role}</small>
          </span>
          <button
            className="icon-button"
            aria-label="退出登录"
            onClick={() => {
              clearSession();
              navigate("/login");
            }}
          >
            <LogOut size={17} />
          </button>
        </div>
      </header>
      <nav className="sidebar">
        {navItems.map(([path, label, Icon]) => (
          <NavLink
            key={path}
            to={path}
            end={path === "/admin"}
            className={({ isActive }) => (isActive ? "active" : undefined)}
          >
            <Icon size={18} />
            <span>{label}</span>
          </NavLink>
        ))}
        <div className="sidebar-note">
          <strong>共享数据版本</strong>
          <span>2026-11-02 / seed 20261102</span>
        </div>
      </nav>
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  );
}

export default function App() {
  const [zoneId, selectZone] = useState<string>(ZONES[0].id);
  const zone = ZONES.find(item => item.id === zoneId) ?? ZONES[0];
  return (
    <ZoneContext.Provider value={{zone, selectZone}}>
    <div className="tomato-app" data-theme="forest-canopy">
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route element={<ProtectedLayout />}>
          <Route path="/admin" element={<DashboardPage />} />
          <Route path="/admin/sensors" element={<SensorPage />} />
          <Route path="/admin/images" element={<ImagePage />} />
          <Route path="/admin/actions" element={<ActionPage />} />
          <Route path="/admin/imports" element={<ImportPage />} />
          <Route path="/admin/evidence/:sessionId" element={<EvidencePage />} />
          <Route path="/assistant" element={<AssistantPage />} />
        </Route>
        <Route path="/" element={<Navigate to="/admin" replace />} />
        <Route path="*" element={<Navigate to="/admin" replace />} />
      </Routes>
    </div>
    </ZoneContext.Provider>
  );
}
