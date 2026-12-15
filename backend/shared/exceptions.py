# backend/shared/exceptions.py
class ApplicationError(Exception):
    """Base exception para todos los errores de la aplicación."""
    def __init__(self, message: str, code: str = "INTERNAL_ERROR"):
        super().__init__(message)
        self.message = message
        self.code = code


class ValidationError(ApplicationError):
    """Error cuando los datos de entrada no cumplen con las reglas de negocio."""
    def __init__(self, message: str, code: str = "VALIDATION_ERROR"):
        super().__init__(message, code)


class InfrastructureError(ApplicationError):
    """Error cuando falla un servicio externo, base de datos o modelo de ML."""
    def __init__(self, message: str, code: str = "INFRASTRUCTURE_ERROR"):
        super().__init__(message, code)