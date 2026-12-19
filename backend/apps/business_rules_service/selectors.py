# backend/apps/business_rules_service/selectors.py
from typing import List, Optional
from .models import BusinessRule
from .dtos import BusinessRuleDTO


class BusinessRuleSelector:
    @staticmethod
    def _to_dto(rule: BusinessRule) -> BusinessRuleDTO:
        return BusinessRuleDTO(
            id=rule.id,
            nombre=rule.nombre,
            clave_columna=rule.clave_columna,
            descripcion_ia=rule.descripcion_ia or "",
            patron_regex_opcional=rule.patron_regex_opcional or "",
            modo_coincidencia=rule.modo_coincidencia,
            prioridad=rule.prioridad,
            activa_por_defecto=rule.activa_por_defecto,
            activo=rule.activo,
        )

    def list_rules(
        self,
        only_active: bool = True,
        rule_ids: Optional[List[int]] = None,
    ) -> List[BusinessRuleDTO]:
        qs = BusinessRule.objects.all()
        if only_active:
            qs = qs.filter(activo=True)
        if rule_ids is not None:
            qs = qs.filter(id__in=rule_ids)
        return [self._to_dto(r) for r in qs.order_by("prioridad", "id")]

    def get_by_id(self, rule_id: int) -> Optional[BusinessRuleDTO]:
        try:
            return self._to_dto(BusinessRule.objects.get(id=rule_id))
        except BusinessRule.DoesNotExist:
            return None