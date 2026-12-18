// frontend/src/components/ui/MetricCard.tsx
import React from "react";

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: React.ReactNode;
  accentColor?: string;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon,
  accentColor = "var(--accent-primary)",
}) => (
  <div className="panel" style={{ display: "flex", flexDirection: "column", gap: 8 }}>
    <div
      style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        color: "var(--text-secondary)",
        fontSize: 12,
        fontWeight: 500,
      }}
    >
      <span>{title}</span>
      {icon && <span style={{ color: accentColor }}>{icon}</span>}
    </div>
    <div
      className="mono"
      style={{
        fontSize: 26,
        fontWeight: 700,
        color: "var(--text-primary)",
        lineHeight: 1.15,
      }}
    >
      {value}
    </div>
    {subtitle && (
      <div style={{ fontSize: 11, color: "var(--text-muted)" }}>{subtitle}</div>
    )}
  </div>
);