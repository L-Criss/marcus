// frontend/src/components/ui/ScoreBar.tsx
import React from "react";

interface ScoreBarProps {
  label: string;
  value: number;
  accent?: "primary" | "ai" | "success" | "warning" | "danger";
}

const COLOR_MAP: Record<NonNullable<ScoreBarProps["accent"]>, string> = {
  primary: "var(--accent-primary)",
  ai: "var(--accent-ai)",
  success: "var(--status-success)",
  warning: "var(--status-warning)",
  danger: "var(--status-danger)",
};

export const ScoreBar: React.FC<ScoreBarProps> = ({
  label,
  value,
  accent,
}) => {
  const clamped = Math.max(0, Math.min(1, value));
  const autoAccent =
    accent ?? (clamped >= 0.72 ? "success" : clamped >= 0.5 ? "warning" : "danger");

  return (
    <div className="score-row">
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          fontSize: 11,
          color: "var(--text-secondary)",
        }}
      >
        <span>{label}</span>
        <span className="mono" style={{ color: "var(--text-primary)", fontWeight: 600 }}>
          {value.toFixed(3)}
        </span>
      </div>
      <div className="score-bar-track">
        <div
          className="score-bar-fill"
          style={{
            width: `${Math.round(clamped * 100)}%`,
            backgroundColor: COLOR_MAP[autoAccent],
          }}
        />
      </div>
    </div>
  );
};