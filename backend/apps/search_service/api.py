#apps/search_service/api.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework import status

from .services import ExcelParserService
from .dtos import SingleSearchRequestDTO
from apps.intelligence_service.services.intelligence_orchestrator import IntelligenceOrchestrator
from apps.catalog_service.selectors import MaterialSelector

class SingleSearchAPI(APIView):
    """Procesa búsquedas individuales desde la barra de texto del Frontend."""
    parser_classes = [JSONParser]

    def post(self, request):
        try:
            dto = SingleSearchRequestDTO(**request.data)
            
            # 1. Vectorizar y extraer entidades con el orquestador de IA
            orchestrator = IntelligenceOrchestrator()
            ai_result = orchestrator.process_text(dto.query)
            
            # 2. Buscar similitud vectorial en Postgres usando catalog_service.MaterialSelector
            selector = MaterialSelector()
            matches = selector.find_similar_materials(
                target_embedding=ai_result.embedding,
                limit=dto.limit
            )
            
            return Response({
                "query": dto.query,
                "entities": getattr(ai_result, 'entities', {}),
                "results": [m.model_dump() for m in matches]
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class BulkBOMSearchAPI(APIView):
    """Procesa archivos Excel (Listas BOM) enviados desde el Frontend."""
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        file_obj = request.FILES.get("file")
        if not file_obj:
            return Response({"error": "Debe adjuntar un archivo Excel (.xlsx, .xls)"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # 1. Parsear el documento Excel
            parsed_items = ExcelParserService.parse_bom_file(file_obj.read())
            
            orchestrator = IntelligenceOrchestrator()
            selector = MaterialSelector()
            processed_items = []

            # 2. Recorrer cada fila e invocar el pipeline de emparejamiento
            for item in parsed_items:
                ai_result = orchestrator.process_text(item["raw_text"])
                matches = selector.find_similar_materials(
                    target_embedding=ai_result.embedding,
                    limit=5
                )
                
                best_match = matches[0].model_dump() if matches else None
                others = [m.model_dump() for m in matches[1:]] if len(matches) > 1 else []

                processed_items.append({
                    "item_id": item["item_id"],
                    "input_text": item["raw_text"],
                    "cantidad": item["cantidad"],
                    "best_match": best_match,
                    "other_candidates": others
                })

            return Response({
                "filename": file_obj.name,
                "total_processed": len(processed_items),
                "items": processed_items
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)