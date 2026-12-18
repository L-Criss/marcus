// frontend/src/components/ui/EmptyState.tsx
import React from "react";
import { AlertTriangle, Inbox, Loader2 } from "lucide-react";

export const LoadingState: React.FC<{ message?: string }> = ({
  message = "Cargando información...",
}) => (
  <div
    className="panel"
    style={{
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      gap: 10,
      padding: 36,
      color: "var(--text-secondary)",
    }}
  >
    <Loader2 size={18} className="spin" />
    <span>{message}</span>
  </div>
);

export const EmptyState: React.FC<{
  title: string;
  description?: string;
  action?: React.ReactNode;
}> = ({ title, description, action }) => (
  <div
    className="panel"
    style={{
      textAlign: "center",
      padding: "40px 20px",
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      gap: 10,
    }}
  >
    <Inbox size={28} color="var(--text-muted)" />
    <div style={{ fontWeight: 600, color: "var(--text-primary)" }}>{title}</div>
    {description && (
      <div style={{ fontSize: 12, color: "var(--text-secondary)", maxWidth: 420 }}>
        {description}
      </div>
    )}
    {action && <div style={{ marginTop: 6 }}>{action}</div>}
  </div>
);

export const ErrorState: React.FC<{
  message: string;
  onRetry?: () => void;
}> = ({ message, onRetry }) => (
  <div className="alert alert-error" role="alert" style={{ justifyContent: "space-between", alignItems: "center" }}>
    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
      <AlertTriangle size={18} />
      <span>{message}</span>
    </div>
    {onRetry && (
      <button type="button" className="btn btn-secondary btn-sm" onClick={onRetry}>
        Reintentar
      </button>
    )}
  </div>
);