Proyecto PSet 2
# Pipeline de Datos NYC Taxi – Mage + PostgreSQL + Docker

## Descripción del proyecto

Este proyecto implementa una solución end-to-end para ingestar, almacenar y transformar datos de viajes de taxi de Nueva York utilizando:

- **Mage AI** como orquestador
- **PostgreSQL** como data warehouse
- **Docker Compose** para levantar todo el entorno de forma reproducible

La solución está separada en dos pipelines:

- **Pipeline 1**: ingesta de datos crudos hacia el esquema `raw`
- **Pipeline 2**: lectura desde `raw`, transformación por bloques y carga hacia el esquema `clean`

---

## Arquitectura

El flujo general es:

```text
Fuente NY Taxi → Pipeline 1 (raw) → PostgreSQL schema raw
→ Pipeline 2 (clean) → PostgreSQL schema clean