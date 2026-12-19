# backend/apps/business_rules_service/api.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import BusinessRule
from .dtos import BusinessRuleCreateDTO, BusinessRuleUpdateDTO
from .selectors import BusinessRuleSelector


class BusinessRuleListCreateAPI(APIView):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.selector = BusinessRuleSelector()

    def get(self, request) -> Response:
        only_active = str(request.query_params.get("all", "false")).lower() != "true"
        rules = self.selector.list_rules(only_active=only_active)
        return Response([r.model_dump() for r in rules], status=status.HTTP_200_OK)

    def post(self, request) -> Response:
        try:
            dto = BusinessRuleCreateDTO(**request.data)
            rule = BusinessRule.objects.create(
                nombre=dto.nombre.strip(),
                clave_columna=dto.clave_columna.strip(),
                descripcion_ia=dto.descripcion_ia.strip(),
                patron_regex_opcional=dto.patron_regex_opcional.strip(),
                modo_coincidencia=dto.modo_coincidencia,
                prioridad=dto.prioridad,
                activa_por_defecto=dto.activa_por_defecto,
                activo=True,
            )
            return Response(
                self.selector._to_dto(rule).model_dump(),
                status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class BusinessRuleDetailAPI(APIView):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.selector = BusinessRuleSelector()

    def get(self, request, rule_id: int) -> Response:
        rule = self.selector.get_by_id(rule_id)
        if not rule:
            return Response({"error": "Regla de negocio no encontrada."}, status=status.HTTP_404_NOT_FOUND)
        return Response(rule.model_dump(), status=status.HTTP_200_OK)

    def patch(self, request, rule_id: int) -> Response:
        try:
            rule = BusinessRule.objects.get(id=rule_id)
        except BusinessRule.DoesNotExist:
            return Response({"error": "Regla de negocio no encontrada."}, status=status.HTTP_404_NOT_FOUND)

        try:
            dto = BusinessRuleUpdateDTO(**request.data)
            for field, val in dto.model_dump(exclude_unset=True).items():
                setattr(rule, field, val)
            rule.save()
            return Response(self.selector._to_dto(rule).model_dump(), status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, rule_id: int) -> Response:
        deleted, _ = BusinessRule.objects.filter(id=rule_id).delete()
        if not deleted:
            return Response({"error": "Regla de negocio no encontrada."}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)