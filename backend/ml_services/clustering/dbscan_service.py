# ml_services/clustering/dbscan_service.py

import numpy as np
from sklearn.cluster import DBSCAN
from typing import List, Dict, Any

class DBSCANEngine:
    def cluster_vectors(
        self, 
        material_ids: List[int], 
        embeddings: List[List[float]], 
        eps: float = 0.25, 
        min_samples: int = 3
    ) -> Dict[int, List[int]]:
        """
        Matemática Pura: Recibe vectores y devuelve un diccionario de
        { cluster_id: [lista_de_material_ids] }
        """
        if not embeddings or len(embeddings) < min_samples:
            return {}

        # 1. Matriz de NumPy
        matrix = np.array(embeddings)

        # 2. Algoritmo DBSCAN con distancia Coseno
        clustering = DBSCAN(eps=eps, min_samples=min_samples, metric='cosine').fit(matrix)
        labels = clustering.labels_

        # 3. Mapear Cluster ID -> Lista de IDs de Materiales
        clusters: Dict[int, List[int]] = {}
        for idx, label in enumerate(labels):
            if label == -1:
                # -1 es ruido (elementos no agrupados)
                continue
            
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(material_ids[idx])

        return clusters