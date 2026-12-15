# backend/apps/catalog_service/api.py
from typing import Any, List
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .repositories import MaterialRepository
from .services import CatalogService
from .dtos import MaterialCreateDTO
from apps.knowledge_service.services import KnowledgeService
from apps.knowledge_service.repositories import KnowledgeRepository
from apps.knowledge_service.selectors import KnowledgeSelector
from apps.intelligence_service.services.intelligence_orchestrator import IntelligenceOrchestrator # <-- Importado

from .selectors import MaterialSelector

class MaterialCreateAPI(APIView):
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        # Inyección manual de dependencias en el punto de entrada
        kn_repo = KnowledgeRepository()
        kn_sel = KnowledgeSelector()
        k_service = KnowledgeService(repository=kn_repo, selector=kn_sel)
        
        intel_service = IntelligenceOrchestrator() # <-- Instanciado
        
        self.service = CatalogService(
            repository=MaterialRepository(),
            knowledge_service=k_service,
            intelligence_service=intel_service # <-- Inyectado
        )

    def post(self, request) -> Response:
        try:
            dto = MaterialCreateDTO(**request.data)
            result = self.service.register_material(dto)
            return Response(result.model_dump(), status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)



class BulkMaterialCreateAPI(APIView):
    """Permite el registro e importación masiva de nuevos materiales oficiales en la BD."""
    
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        kn_repo = KnowledgeRepository()
        kn_sel = KnowledgeSelector()
        k_service = KnowledgeService(repository=kn_repo, selector=kn_sel)
        intel_service = IntelligenceOrchestrator()
        
        self.service = CatalogService(
            repository=MaterialRepository(),
            knowledge_service=k_service,
            intelligence_service=intel_service
        )

    def post(self, request) -> Response:
        try:
            raw_items = request.data if isinstance(request.data, list) else request.data.get("materials", [])
            if not raw_items:
                return Response({"error": "Se requiere una lista de materiales en el payload"}, status=status.HTTP_400_BAD_REQUEST)

            dtos = [MaterialCreateDTO(**item) for item in raw_items]
            total_created = self.service.bulk_register_materials(dtos)
            
            return Response({
                "message": f"Se registraron exitosamente {total_created} materiales.",
                "total_created": total_created
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)