#backend/shared/exception_handler.py

from typing import Any, Dict, Optional
from pydantic import ValidationError as PydanticValidationError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler
from .exceptions import (
    ApplicationError,
    ValidationError,
    DomainRuleError,
    NotFoundError,
    InfrastructureError,
)


def marcus_exception_handler(exc: Exception, context: Dict[str, Any]) -> Optional[Response]:
    """
    Manejador global de excepciones para Django REST Framework.
    Garantiza un contrato uniforme de errores JSON en todos los endpoints de MARCUS:
    {
        "code": "ERROR_CODE",
        "error": "Mensaje legible para el cliente",
        "details": [...]  # Opcional, presente en errores de validación de campos
    }
    """
    if isinstance(exc, PydanticValidationError):
        formatted_errors = [
            {
                "field": ".".join(str(loc) for loc in err.get("loc", [])),
                "message": err.get("msg", "Valor inválido"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]
        return Response(
            {
                "code": "VALIDATION_ERROR",
                "error": "Los datos enviados no cumplen con el esquema esperado.",
                "details": formatted_errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, ValidationError):
        return Response(
            {"code": exc.code, "error": exc.message},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, NotFoundError):
        return Response(
            {"code": exc.code, "error": exc.message},
            status=status.HTTP_404_NOT_FOUND,
        )

    if isinstance(exc, DomainRuleError):
        return Response(
            {"code": exc.code, "error": exc.message},
            status=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    if isinstance(exc, InfrastructureError):
        return Response(
            {"code": exc.code, "error": exc.message},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    if isinstance(exc, ApplicationError):
        return Response(
            {"code": exc.code, "error": exc.message},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Delegar excepciones estándar de DRF (404, 405, ParseError, etc.) y normalizar formato
    response = drf_exception_handler(exc, context)
    if response is not None:
        detail = response.data.get("detail", str(response.data)) if isinstance(response.data, dict) else str(response.data)
        response.data = {
            "code": f"HTTP_{response.status_code}",
            "error": str(detail),
            "details": response.data if isinstance(response.data, (dict, list)) else None,
        }
    return response