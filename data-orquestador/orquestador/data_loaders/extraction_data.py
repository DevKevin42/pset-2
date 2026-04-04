if 'data_loader' not in globals():
    from mage_ai.data_preparation.decorators import data_loader
if 'test' not in globals():
    from mage_ai.data_preparation.decorators import test

import pandas as pd


@data_loader
def load_data(*args, **kwargs):
    """
    Extrae un chunk del mes indicado.
    """

    enlaces = [
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-02.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-03.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-04.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-05.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-06.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-07.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-08.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-09.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-10.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-11.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-12.parquet"
    ]

    indice_mes = kwargs.get('indice_mes', 0)
    offset = kwargs.get('offset', 0)
    tamano = kwargs.get('tamano', 100000)

    if indice_mes < 0 or indice_mes > 11:
        raise ValueError(f'El indice_mes debe estar entre 0 y 11. Valor recibido: {indice_mes}')

    if offset < 0:
        raise ValueError(f'El offset no puede ser negativo. Valor recibido: {offset}')

    if tamano <= 0:
        raise ValueError(f'El tamano debe ser mayor que 0. Valor recibido: {tamano}')

    URL = enlaces[indice_mes]

    print('Iniciando la extracción de datos')
    print(f'Indice recibido: {indice_mes}')
    print(f'Mes a procesar: {indice_mes + 1}')
    print(f'Offset recibido: {offset}')
    print(f'Tamaño del chunk: {tamano}')
    print(f'URL utilizada: {URL}')

    datos_crudos = pd.read_parquet(URL)

    total_filas_mes = len(datos_crudos)
    fin = offset + tamano

    chunk = datos_crudos.iloc[offset:fin].copy()

    hay_mas_datos_en_mes = fin < total_filas_mes

    print(f'Total de filas del mes: {total_filas_mes}')
    print(f'Filas extraídas en este chunk: {len(chunk)}')
    print(f'¿Hay más datos en este mes?: {hay_mas_datos_en_mes}')

    return {
        'datos_crudos_chunk': chunk,
        'indice_mes': indice_mes,
        'offset': offset,
        'tamano': tamano,
        'hay_mas_datos_en_mes': hay_mas_datos_en_mes,
        'total_filas_mes': total_filas_mes
    }


@test
def test_output(output, *args) -> None:
    assert output is not None, 'La salida está indefinida'
    assert isinstance(output, dict), 'La salida debe ser un diccionario'
    assert 'datos_crudos_chunk' in output, 'Falta datos_crudos_chunk en la salida'
    assert 'indice_mes' in output, 'Falta indice_mes en la salida'
    assert 'offset' in output, 'Falta offset en la salida'
    assert 'tamano' in output, 'Falta tamano en la salida'
    assert 'hay_mas_datos_en_mes' in output, 'Falta hay_mas_datos_en_mes en la salida'