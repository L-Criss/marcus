-- ml_services/vector_db/init_vector_extensions.sql

-- 1. Habilitar la extensión de vectores en PostgreSQL
CREATE EXTENSION IF NOT EXISTS pgvector;

-- 2. Crear una base de datos limpia para el entorno si no existe
-- CREATE DATABASE crissnex_material_ai;

-- 3. Nota: Las tablas y las columnas de tipo `vector(1024)` se generarán 
-- automáticamente cuando ejecutes 'python manage.py migrate' gracias a la librería django-pgvector.