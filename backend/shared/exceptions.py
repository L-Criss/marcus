# backend/shared/exceptions.py
class ApplicationError(Exception):
    """Excepción base para todos los errores controlados de MARCUS."""
    def __init__(self, message: str, code: str = "INTERNAL_ERROR"):
        super().__init__(message)
        self.message = message
        self.code = code


class ValidationError(ApplicationError):
    """Error cuando los datos de entrada no cumplen con el esquema o formato."""
    def __init__(self, message: str, code: str = "VALIDATION_ERROR"):
        super().__init__(message, code)


class DomainRuleError(ApplicationError):
    """Error cuando se viola una invariante o regla de negocio del dominio."""
    def __init__(self, message: str, code: str = "DOMAIN_RULE_ERROR"):
        super().__init__(message, code)


class NotFoundError(ApplicationError):
    """Error cuando una entidad solicitada no existe."""
    def __init__(self, message: str, code: str = "NOT_FOUND"):
        super().__init__(message, code)


class InfrastructureError(ApplicationError):
    """Error cuando falla un servicio externo, base de datos o runtime de ML."""
    def __init__(self, message: str, code: str = "INFRASTRUCTURE_ERROR"):
        super().__init__(message, code)