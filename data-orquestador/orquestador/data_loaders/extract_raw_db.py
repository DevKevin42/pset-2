if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test

from mage_ai.settings.repo import get_repo_path
from mage_ai.io.config import ConfigFileLoader
from mage_ai.io.postgres import Postgres
from os import path
from pandas import DataFrame
import pandas as pd


@data_loader
def load_data_from_postgres_in_chunks(*args, **kwargs) -> DataFrame:
    """
    Extrae un solo bloque de datos desde PostgreSQL.
    """

    schema_name = 'raw'
    table_name = 'ny_taxi_trips'
    config_path = path.join(get_repo_path(), 'io_config.yaml')
    config_profile = 'default'

    tamano = kwargs.get('tamano', 10000)
    offset = kwargs.get('offset', 0)

    print(f'Extrayendo bloque desde raw.{table_name}')
    print(f'OFFSET: {offset}')
    print(f'TAMAÑO: {tamano}')

    query = f"""
    SELECT *
    FROM {schema_name}.{table_name}
    LIMIT {tamano} OFFSET {offset}
    """

    with Postgres.with_config(ConfigFileLoader(config_path, config_profile)) as loader:
        df_chunk = loader.load(query)

    print(f'Filas extraídas en este bloque: {len(df_chunk)}')

    return df_chunk


@test
def test_output(output, *args) -> None:
    """
    Template code for testing the output of the block.
    """
    assert output is not None, 'The output is undefined'
    assert isinstance(output, pd.DataFrame), 'La salida debe ser un DataFrame'
