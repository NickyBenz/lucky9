import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./app/AppShell";
import { AgentProvider } from "./features/agent/AgentContext";
import { InventoryPage } from "./features/inventory/InventoryPage";
import { StatusPage } from "./features/status/StatusPage";
import { DetailerPage } from "./features/detailers/DetailerPage";
import { MarginPage } from "./features/margin/MarginPage";
import { SettingsPage } from "./features/settings/SettingsPage";
import { FleetProvider } from "./store/FleetContext";
import "./styles/index.css";
import "maplibre-gl/dist/maplibre-gl.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <FleetProvider>
      <AgentProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<AppShell />}>
              <Route path="/" element={<InventoryPage />} />
              <Route path="/inventory" element={<Navigate to="/" replace />} />
              <Route path="/status" element={<StatusPage />} />
              <Route path="/detailers" element={<DetailerPage />} />
              <Route path="/margin" element={<MarginPage />} />
              <Route path="/settings" element={<SettingsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AgentProvider>
    </FleetProvider>
  </React.StrictMode>,
);
