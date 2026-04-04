from mage_ai.settings.repo import get_repo_path
from mage_ai.io.config import ConfigFileLoader
from mage_ai.io.postgres import Postgres
from os import path
import requests

if 'data_exporter' not in globals():
    from mage_ai.data_preparation.decorators import data_exporter


@data_exporter
def export_data_to_postgres(data, **kwargs) -> None:
    """
    Carga un chunk en raw y decide si continúa con el mismo mes,
    pasa al siguiente mes o dispara pipeline 2.
    """

    schema_name = 'raw'
    table_name = 'ny_taxi_trips'
    config_path = path.join(get_repo_path(), 'io_config.yaml')
    config_profile = 'default'

    chunk = data['datos_crudos_chunk']
    indice_mes = data['indice_mes']
    offset = data['offset']
    tamano = data['tamano']
    hay_mas_datos_en_mes = data['hay_mas_datos_en_mes']

    print(f'Iniciando carga del chunk del mes índice: {indice_mes}')
    print(f'Offset actual: {offset}')
    print(f'Tamaño del chunk recibido: {len(chunk)}')
    print(f'¿Hay más datos en este mes?: {hay_mas_datos_en_mes}')

    if chunk.empty:
        print('El chunk está vacío. No se realizará carga.')
        return

    with Postgres.with_config(ConfigFileLoader(config_path, config_profile)) as loader:
        if indice_mes == 0 and offset == 0:
            loader.export(
                chunk,
                schema_name,
                table_name,
                index=False,
                if_exists='replace'
            )
        else:
            loader.export(
                chunk,
                schema_name,
                table_name,
                index=False,
                if_exists='append'
            )

    print('Chunk cargado correctamente en PostgreSQL')

    URL_PIPELINE_1 = 'http://localhost:6789/api/pipeline_schedules/3/pipeline_runs/7f6f42f58d9c4cd9b0a5d6c6c9709b4b'
    URL_PIPELINE_2 = 'http://localhost:6789/api/pipeline_schedules/2/pipeline_runs/69b0960335974147b7095aad0c8ce5eb'

    headers = {
        'Content-Type': 'application/json'
    }

    if hay_mas_datos_en_mes:
        siguiente_offset = offset + tamano

        print(f'Se lanzará automáticamente el siguiente chunk del mismo mes')
        print(f'Mismo indice_mes: {indice_mes}')
        print(f'Siguiente offset: {siguiente_offset}')

        payload = {
            "pipeline_run": {
                "variables": {
                    "indice_mes": indice_mes,
                    "offset": siguiente_offset,
                    "tamano": tamano
                }
            }
        }

        print(f'POST a pipeline 1: {URL_PIPELINE_1}')
        print(f'Payload pipeline 1: {payload}')

        response = requests.post(
            URL_PIPELINE_1,
            headers=headers,
            json=payload,
            timeout=30
        )

        print(f'Respuesta al lanzar siguiente chunk del mismo mes: {response.status_code}')
        print(response.text)
        response.raise_for_status()

    else:
        if indice_mes < 11:
            siguiente_mes = indice_mes + 1

            print(f'El mes {indice_mes + 1} ha terminado.')
            print(f'Se lanzará automáticamente el siguiente mes: {siguiente_mes + 1}')

            payload = {
                "pipeline_run": {
                    "variables": {
                        "indice_mes": siguiente_mes,
                        "offset": 0,
                        "tamano": tamano
                    }
                }
            }

            print(f'POST a pipeline 1: {URL_PIPELINE_1}')
            print(f'Payload pipeline 1: {payload}')

            response = requests.post(
                URL_PIPELINE_1,
                headers=headers,
                json=payload,
                timeout=30
            )

            print(f'Respuesta al lanzar siguiente mes: {response.status_code}')
            print(response.text)
            response.raise_for_status()

        else:
            print('Ya se cargaron los 12 meses. Se lanzará automáticamente el pipeline 2.')

            payload = {
                "pipeline_run": {
                    "variables": {
                        "offset": 0,
                        "tamano": 10000
                    }
                }
            }

            print(f'POST a pipeline 2: {URL_PIPELINE_2}')
            print(f'Payload pipeline 2: {payload}')

            response = requests.post(
                URL_PIPELINE_2,
                headers=headers,
                json=payload,
                timeout=30
            )

            print(f'Respuesta al lanzar pipeline 2: {response.status_code}')
            print(response.text)
            response.raise_for_status()