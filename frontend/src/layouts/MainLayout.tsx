// frontend/src/layouts/MainLayout.tsx
import React, { useEffect, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import {
  Activity,
  BookOpen,
  Boxes,
  DollarSign,
  History,
  LayoutDashboard,
  Menu,
  Sparkles,
  BrainCircuit,
} from "lucide-react";
import { analyticsService } from "../services/analyticsService";

interface NavMeta {
  title: string;
  description: string;
}

const ROUTE_META: Record<string, NavMeta> = {
  "/": {
    title: "Dashboard Ejecutivo",
    description: "Indicadores reales de calidad, cobertura económica y matching",
  },
  "/catalogo": {
    title: "Maestro de Materiales",
    description: "Única autoridad sobre el catálogo corporativo MARCUS",
  },
  "/bom": {
    title: "Matching Inteligente BOM",
    description: "Asistencia a la decisión técnica en modo individual y masivo",
  },
  "/experiments": {
    title: "Laboratorio de Estrategias IA",
    description: "Comparativa Embudo Híbrido vs. Qwen Directo, latencia por etapa, RAM y CPU",
  },
  "/sesiones": {
    title: "Historial de Sesiones",
    description: "Trazabilidad de consultas individuales y cargas BOM",
  },
  "/pricing": {
    title: "Información Económica",
    description: "Historial de compras ERP e ingesta por lote",
  },
  "/learning": {
    title: "Aprendizaje Continuo",
    description: "Descubrimiento de categorías DBSCAN y compilación JSONL",
  },
  "/knowledge": {
    title: "Conocimiento Técnico",
    description: "Taxonomía de categorías, esquemas y sinónimos",
  },
};

export const MainLayout: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">(
    "checking"
  );

  useEffect(() => {
    let active = true;
    analyticsService
      .getDashboardSummary()
      .then(() => {
        if (active) setApiStatus("online");
      })
      .catch(() => {
        if (active) setApiStatus("offline");
      });
    return () => {
      active = false;
    };
  }, []);

  const meta =
    ROUTE_META[location.pathname] ??
    (location.pathname.startsWith("/material/")
      ? {
          title: "Detalle de Material",
          description: "Ficha técnica y cobertura económica del material",
        }
      : {
          title: "MARCUS",
          description: "Multi-model AI Retrieval and Catalog Understanding System",
        });

  const closeSidebar = () => setSidebarOpen(false);

  return (
    <div className="app-shell">
      <div
        className={`sidebar-backdrop ${sidebarOpen ? "open" : ""}`}
        onClick={closeSidebar}
      />

      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="sidebar-brand">
          <div className="sidebar-logo">M</div>
          <div>
            <div className="sidebar-title">MARCUS</div>
            <div className="sidebar-subtitle">Industrial AI Catalog</div>
          </div>
        </div>

        <nav className="sidebar-nav" aria-label="Navegación principal">
          <div className="nav-section-label">Principal</div>
          <NavLink to="/" end className="nav-link" onClick={closeSidebar}>
            <LayoutDashboard size={17} />
            Dashboard
          </NavLink>
          <NavLink to="/bom" className="nav-link" onClick={closeSidebar}>
            <Sparkles size={17} />
            Matching BOM
          </NavLink>
          <NavLink to="/experiments" className="nav-link" onClick={closeSidebar}>
            <Activity size={17} />
            Laboratorio IA
          </NavLink>
          <NavLink to="/sesiones" className="nav-link" onClick={closeSidebar}>
            <History size={17} />
            Sesiones
          </NavLink>

          <div className="nav-section-label">Dominios</div>
          <NavLink to="/catalogo" className="nav-link" onClick={closeSidebar}>
            <Boxes size={17} />
            Catálogo
          </NavLink>
          <NavLink to="/pricing" className="nav-link" onClick={closeSidebar}>
            <DollarSign size={17} />
            Pricing
          </NavLink>
          <NavLink to="/learning" className="nav-link" onClick={closeSidebar}>
            <BrainCircuit size={17} />
            Learning
          </NavLink>
          <NavLink to="/knowledge" className="nav-link" onClick={closeSidebar}>
            <BookOpen size={17} />
            Knowledge
          </NavLink>
        </nav>

        <div className="sidebar-footer">
          Asistencia a la decisión técnica.
          <br />
          Sin asignación automática.
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="mobile-menu-btn"
              onClick={() => setSidebarOpen((v) => !v)}
              aria-label="Abrir menú"
            >
              <Menu size={18} />
            </button>
            <div>
              <div className="topbar-module-title">{meta.title}</div>
              <div className="topbar-module-desc">{meta.description}</div>
            </div>
          </div>

          <div className="connection-pill" title="Estado de conexión con Django API">
            <span
              className={`connection-dot ${
                apiStatus === "online"
                  ? "online"
                  : apiStatus === "offline"
                  ? "offline"
                  : ""
              }`}
            />
            {apiStatus === "online"
              ? "API conectada"
              : apiStatus === "offline"
              ? "API sin conexión"
              : "Verificando API..."}
          </div>
        </header>

        <main className="content-container">{children}</main>
      </div>
    </div>
  );
};