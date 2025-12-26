"""
Extracción de Datos GPS
========================

Extrae timestamp + GPS (lat, long) de archivos TXT originales
y los consolida en un único CSV para análisis de movimiento.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import sys


def parse_timestamp(date_str: str, time_str: str) -> str:
    """
    Convierte rtcDate + rtcTime a timestamp Unix.
    
    Formato entrada:
    - date: "05/24/2024"
    - time: "00:57:04.41"
    
    Retorna: timestamp Unix en segundos (float)
    """
    try:
        # Combinar fecha y hora
        datetime_str = f"{date_str} {time_str}"
        # Parsear (ajustar formato según datos)
        dt = datetime.strptime(datetime_str, "%m/%d/%Y %H:%M:%S.%f")
        # Convertir a timestamp Unix
        return dt.timestamp()
    except Exception as e:
        print(f"Error parseando fecha/hora: {date_str} {time_str} - {e}")
        return None


def extraer_gps_de_archivo(filepath: str) -> pd.DataFrame:
    """
    Extrae timestamp, lat, long de un archivo TXT.
    
    Columnas extraídas:
    - rtcDate, rtcTime → timestamp
    - gps_Lat → latitud (dividir por 10^7)
    - gps_Long → longitud (dividir por 10^7)
    """
    print(f"  Procesando: {Path(filepath).name}...", end=" ")
    
    try:
        # Leer CSV
        df = pd.read_csv(filepath)
        
        # Verificar columnas necesarias
        required = ['rtcDate', 'rtcTime', 'gps_Lat', 'gps_Long']
        if not all(col in df.columns for col in required):
            print(f"❌ Columnas faltantes")
            return None
        
        # Crear timestamp
        df['timestamp'] = df.apply(
            lambda row: parse_timestamp(row['rtcDate'], row['rtcTime']),
            axis=1
        )
        
        # Filtrar filas con timestamp válido
        df = df[df['timestamp'].notna()].copy()
        
        # Convertir GPS de entero escalado a decimal
        df['latitude'] = df['gps_Lat'] / 1e7
        df['longitude'] = df['gps_Long'] / 1e7
        
        # Seleccionar solo columnas necesarias
        result = df[['timestamp', 'latitude', 'longitude']].copy()
        
        print(f"✓ {len(result)} muestras")
        return result
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def consolidar_archivos_gps(data_dir: str, output_file: str, 
                            file_range: tuple = (105, 128)):
    """
    Consolida datos GPS de múltiples archivos TXT.
    
    Parámetros:
    -----------
    data_dir : str
        Directorio con archivos dataLog000XX.TXT
    output_file : str
        Ruta del archivo CSV de salida
    file_range : tuple
        (inicio, fin) de archivos a procesar (inclusive)
    """
    print("\n" + "="*70)
    print("EXTRACCIÓN DE DATOS GPS")
    print("="*70)
    
    data_path = Path(data_dir)
    
    if not data_path.exists():
        print(f"❌ Error: Directorio no encontrado: {data_dir}")
        return
    
    # Listar archivos en rango
    start, end = file_range
    dataframes = []
    
    print(f"\nProcesando archivos {start:05d} a {end:05d}:")
    
    for i in range(start, end + 1):
        filename = f"dataLog{i:05d}.TXT"
        filepath = data_path / filename
        
        if not filepath.exists():
            print(f"  ⚠️  Archivo no encontrado: {filename}")
            continue
        
        df = extraer_gps_de_archivo(str(filepath))
        if df is not None:
            dataframes.append(df)
    
    if not dataframes:
        print("\n❌ No se pudo extraer datos de ningún archivo")
        return
    
    # Concatenar todos los DataFrames
    print(f"\nConsolidando {len(dataframes)} archivos...")
    df_consolidado = pd.concat(dataframes, ignore_index=True)
    
    # Ordenar por timestamp
    df_consolidado = df_consolidado.sort_values('timestamp').reset_index(drop=True)
    
    # Eliminar duplicados (misma posición y tiempo)
    df_consolidado = df_consolidado.drop_duplicates(subset=['timestamp'], keep='first')
    
    # Guardar
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_consolidado.to_csv(output_file, index=False)
    
    print(f"\n✓ Consolidación completada")
    print(f"  Total de muestras GPS: {len(df_consolidado):,}")
    print(f"  Duración: {df_consolidado['timestamp'].max() - df_consolidado['timestamp'].min():.1f} segundos")
    print(f"  Archivo guardado: {output_file}")
    print("="*70 + "\n")


if __name__ == "__main__":
    # Configuración
    DATA_DIR = "data/raw/data_txt"
    OUTPUT_FILE = "data/raw/data_gps/data_105_128_gps.csv"
    FILE_RANGE = (105, 128)  # Archivos a procesar
    
    # Ejecutar
    consolidar_archivos_gps(DATA_DIR, OUTPUT_FILE, FILE_RANGE)
