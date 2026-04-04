import pandas as pd
from pandas import DataFrame
from mage_ai.settings.repo import get_repo_path
from mage_ai.io.config import ConfigFileLoader
from mage_ai.io.postgres import Postgres
from os import path
import requests

if 'transformer' not in globals():
    from mage_ai.data_preparation.decorators import transformer


@transformer
def clean_data_in_chunks(df: DataFrame, *args, **kwargs) -> DataFrame:
    """
    Limpia un solo bloque, lo guarda en clean y desencadena el siguiente bloque.
    """

    schema_name = 'clean'
    table_name = 'ny_taxi_trips_clean'
    config_path = path.join(get_repo_path(), 'io_config.yaml')
    config_profile = 'default'

    offset = kwargs.get('offset', 0)
    tamano = kwargs.get('tamano', 10000)

    print(f'Iniciando transformación del bloque OFFSET={offset}, TAMAÑO={tamano}')
    print(f'Filas recibidas: {len(df)}')

    if df.empty:
        print('No hay más datos para transformar.')
        return df

    chunk = df.copy()

    # 1. Normalizar nombres de columnas
    chunk.columns = [col.strip().lower() for col in chunk.columns]

    # 2. Convertir fechas
    chunk['tpep_pickup_datetime'] = pd.to_datetime(
        chunk['tpep_pickup_datetime'],
        errors='coerce'
    )
    chunk['tpep_dropoff_datetime'] = pd.to_datetime(
        chunk['tpep_dropoff_datetime'],
        errors='coerce'
    )

    # 3. Convertir columnas numéricas
    numeric_columns = [
        'vendorid',
        'passenger_count',
        'trip_distance',
        'ratecodeid',
        'pulocationid',
        'dolocationid',
        'payment_type',
        'fare_amount',
        'extra',
        'mta_tax',
        'tip_amount',
        'tolls_amount',
        'improvement_surcharge',
        'total_amount',
        'congestion_surcharge',
        'airport_fee',
        'cbd_congestion_fee',
    ]

    for col in numeric_columns:
        if col in chunk.columns:
            chunk[col] = pd.to_numeric(chunk[col], errors='coerce')

    # 4. Limpiar categórica
    if 'store_and_fwd_flag' in chunk.columns:
        chunk['store_and_fwd_flag'] = (
            chunk['store_and_fwd_flag']
            .astype(str)
            .str.strip()
            .str.upper()
        )

    # 5. Eliminar nulos críticos
    critical_columns = [
        'tpep_pickup_datetime',
        'tpep_dropoff_datetime',
        'trip_distance',
        'total_amount',
        'pulocationid',
        'dolocationid',
    ]
    existing_critical = [col for col in critical_columns if col in chunk.columns]
    chunk = chunk.dropna(subset=existing_critical)

    # 6. Reglas básicas
    chunk = chunk[chunk['tpep_dropoff_datetime'] >= chunk['tpep_pickup_datetime']]
    chunk = chunk[chunk['trip_distance'] >= 0]
    chunk = chunk[chunk['total_amount'] >= 0]

    if 'passenger_count' in chunk.columns:
        chunk = chunk[chunk['passenger_count'] >= 0]

    # 7. Duración del viaje
    chunk['trip_duration_min'] = (
        chunk['tpep_dropoff_datetime'] - chunk['tpep_pickup_datetime']
    ).dt.total_seconds() / 60

    # 8. Filtrar absurdos
    chunk = chunk[chunk['trip_duration_min'] >= 0]
    chunk = chunk[chunk['trip_duration_min'] <= 300]

    if 'trip_distance' in chunk.columns:
        chunk = chunk[chunk['trip_distance'] <= 100]

    # 9. Validar banderas
    if 'store_and_fwd_flag' in chunk.columns:
        chunk = chunk[chunk['store_and_fwd_flag'].isin(['Y', 'N'])]

    # 10. Recalcular total
    amount_columns = [
        'fare_amount',
        'extra',
        'mta_tax',
        'tip_amount',
        'tolls_amount',
        'improvement_surcharge',
        'congestion_surcharge',
        'airport_fee',
        'cbd_congestion_fee',
    ]
    existing_amounts = [col for col in amount_columns if col in chunk.columns]

    if existing_amounts:
        chunk['calculated_total_amount'] = chunk[existing_amounts].fillna(0).sum(axis=1)
        chunk['total_diff'] = (chunk['total_amount'] - chunk['calculated_total_amount']).abs()

    print(f'Filas luego de limpieza: {len(chunk)}')

    # Guardar en clean
    with Postgres.with_config(ConfigFileLoader(config_path, config_profile)) as loader:
        if offset == 0:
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

    print('Bloque guardado en schema clean')

    # Disparar siguiente bloque
    if len(df) == tamano:
        siguiente_offset = offset + tamano

        URL_PIPELINE_2 = 'http://localhost:6789/api/pipeline_schedules/2/pipeline_runs/69b0960335974147b7095aad0c8ce5eb'

        payload = {
            "pipeline_run": {
                "variables": {
                    "offset": siguiente_offset,
                    "tamano": tamano
                }
            }
        }

        response = requests.post(
            URL_PIPELINE_2,
            headers={'Content-Type': 'application/json'},
            json=payload,
            timeout=30
        )

        print(f'Se lanzó el siguiente bloque con offset={siguiente_offset}')
        print(f'Respuesta HTTP: {response.status_code}')
        print(response.text)
    else:
        print('Último bloque procesado. Pipeline 2 finalizado.')

    return chunk