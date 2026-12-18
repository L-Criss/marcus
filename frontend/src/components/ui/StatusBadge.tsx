// frontend/src/components/ui/StatusBadge.tsx
import React from "react";
import type {
  ItemDecisionStatus,
  MaterialStatus,
  SessionStatus,
} from "../../types/marcus";

type BadgeVariant = "success" | "warning" | "danger" | "info" | "ai" | "neutral";

interface StatusBadgeProps {
  label: string;
  variant?: BadgeVariant;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({
  label,
  variant = "neutral",
}) => <span className={`badge badge-${variant}`}>{label}</span>;

export const MaterialStatusBadge: React.FC<{ status: MaterialStatus }> = ({
  status,
}) => {
  switch (status) {
    case "ACTIVE":
      return <StatusBadge label="ACTIVE" variant="success" />;
    case "DRAFT":
      return <StatusBadge label="DRAFT" variant="warning" />;
    case "DEPRECATED":
      return <StatusBadge label="DEPRECATED" variant="danger" />;
    default:
      return <StatusBadge label={status} variant="neutral" />;
  }
};

export const SessionStatusBadge: React.FC<{ status: SessionStatus }> = ({
  status,
}) => {
  switch (status) {
    case "READY_FOR_REVIEW":
      return <StatusBadge label="Lista para revisión" variant="info" />;
    case "PROCESSING":
      return <StatusBadge label="Procesando..." variant="ai" />;
    case "CLOSED":
      return <StatusBadge label="Cerrada" variant="success" />;
    case "FAILED":
      return <StatusBadge label="Error" variant="danger" />;
    default:
      return <StatusBadge label={status} variant="neutral" />;
  }
};

export const DecisionStatusBadge: React.FC<{ status: ItemDecisionStatus }> = ({
  status,
}) => {
  switch (status) {
    case "MATCHED":
      return <StatusBadge label="Código asignado" variant="success" />;
    case "NEW_CODE_REQUIRED":
      return <StatusBadge label="Nuevo código requerido" variant="danger" />;
    case "PENDING":
    default:
      return <StatusBadge label="Pendiente de revisión" variant="warning" />;
  }
};