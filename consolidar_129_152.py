"""
Consolidación de datos del dataLog 129 al 152 (con acelerómetro y giroscopio)
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

def parse_timestamp(rtc_date: str, rtc_time: str) -> float:
    """
    Convierte rtcDate y rtcTime a timestamp Unix.
    
    Formato esperado:
    - rtcDate: MM/DD/YYYY
    - rtcTime: HH:MM:SS.cs (centisegundos)
    """
    try:
        # Eliminar centisegundos del tiempo (todo después del segundo punto)
        time_parts = rtc_time.split('.')
        clean_time = '.'.join(time_parts[:2]) if len(time_parts) > 1 else rtc_time
        
        # Combinar fecha y hora
        datetime_str = f"{rtc_date} {clean_time}"
        # Parsear con formato específico (MM/DD/YYYY HH:MM:SS.cs)
        dt = datetime.strptime(datetime_str, "%m/%d/%Y %H:%M:%S.%f")
        # Convertir a timestamp Unix
        return dt.timestamp()
    except Exception as e:
        return np.nan


def procesar_archivo_txt(filepath: str) -> pd.DataFrame:
    """
    Procesa un archivo TXT y extrae datos de acelerómetro y giroscopio.
    
    Columnas esperadas:
    - rtcDate, rtcTime (para timestamp)
    - aX, aY, aZ (acelerómetro)
    - gX, gY, gZ (giroscopio)
    """
    print(f"  Procesando {Path(filepath).name}...", end='')
    
    try:
        # Leer archivo CSV (usar ; o , como separador)
        df = pd.read_csv(filepath, sep=',', skipinitialspace=True)
        
        # Si no funcionó con coma, probar con punto y coma
        if 'rtcDate' not in df.columns:
            df = pd.read_csv(filepath, sep=';', skipinitialspace=True)
        
        # Verificar columnas necesarias (nombres actualizados)
        required_cols = ['rtcDate', 'rtcTime', 'aX', 'aY', 'aZ', 
                        'gX', 'gY', 'gZ']
        
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            print(f" ⚠️  Faltan columnas: {missing_cols}")
            return None
        
        # Crear timestamp
        df['timestamp'] = df.apply(lambda row: parse_timestamp(row['rtcDate'], row['rtcTime']), axis=1)
        
        # Seleccionar y renombrar columnas
        df_clean = pd.DataFrame({
            'timestamp': df['timestamp'],
            'accel_x': pd.to_numeric(df['aX'], errors='coerce'),
            'accel_y': pd.to_numeric(df['aY'], errors='coerce'),
            'accel_z': pd.to_numeric(df['aZ'], errors='coerce'),
            'gyro_x': pd.to_numeric(df['gX'], errors='coerce'),
            'gyro_y': pd.to_numeric(df['gY'], errors='coerce'),
            'gyro_z': pd.to_numeric(df['gZ'], errors='coerce')
        })
        
        # Eliminar filas con timestamp NaN
        df_clean = df_clean.dropna(subset=['timestamp'])
        
        print(f" ✓ {len(df_clean)} muestras")
        return df_clean
        
    except Exception as e:
        print(f" ❌ Error: {e}")
        return None


def consolidar_archivos_129_152():
    """
    Consolida archivos dataLog00129.TXT hasta dataLog00152.TXT
    """
    print("="*70)
    print("CONSOLIDACIÓN DE DATOS: dataLog 129-152")
    print("="*70)
    
    base_dir = Path("data/raw/data_txt")
    output_dir = Path("data/raw/data_gyro")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Rango de archivos
    start_file = 129
    end_file = 152
    
    print(f"\nProcesando archivos del {start_file} al {end_file}...")
    print("-"*70)
    
    dataframes = []
    
    for file_num in range(start_file, end_file + 1):
        filename = f"dataLog{file_num:05d}.TXT"
        filepath = base_dir / filename
        
        if not filepath.exists():
            print(f"  ⚠️  {filename} no encontrado")
            continue
        
        df = procesar_archivo_txt(str(filepath))
        
        if df is not None and len(df) > 0:
            dataframes.append(df)
    
    if not dataframes:
        print("\n❌ No se pudo procesar ningún archivo")
        return
    
    # Consolidar todos los DataFrames
    print("\n" + "-"*70)
    print("Consolidando datos...")
    
    df_consolidated = pd.concat(dataframes, ignore_index=True)
    
    # Ordenar por timestamp
    df_consolidated = df_consolidated.sort_values('timestamp').reset_index(drop=True)
    
    # Eliminar duplicados por timestamp
    before_dedup = len(df_consolidated)
    df_consolidated = df_consolidated.drop_duplicates(subset=['timestamp'], keep='first')
    after_dedup = len(df_consolidated)
    
    if before_dedup > after_dedup:
        print(f"  ✓ Eliminados {before_dedup - after_dedup} duplicados")
    
    # Estadísticas
    print("\n" + "="*70)
    print("RESUMEN")
    print("="*70)
    print(f"Archivos procesados: {len(dataframes)}/{end_file - start_file + 1}")
    print(f"Total de muestras: {len(df_consolidated):,}")
    
    # Duración
    duration_seconds = df_consolidated['timestamp'].max() - df_consolidated['timestamp'].min()
    duration_hours = duration_seconds / 3600
    print(f"Duración: {duration_seconds:.1f} segundos ({duration_hours:.1f} horas)")
    
    # Rango de fechas
    first_timestamp = df_consolidated['timestamp'].min()
    last_timestamp = df_consolidated['timestamp'].max()
    first_date = datetime.fromtimestamp(first_timestamp)
    last_date = datetime.fromtimestamp(last_timestamp)
    print(f"Desde: {first_date.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Hasta: {last_date.strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Frecuencia de muestreo estimada
    sample_rate = len(df_consolidated) / duration_seconds
    print(f"Frecuencia de muestreo estimada: {sample_rate:.1f} Hz")
    
    # Verificar valores NaN
    nan_counts = df_consolidated.isna().sum()
    if nan_counts.sum() > 0:
        print(f"\n⚠️  Valores NaN encontrados:")
        for col, count in nan_counts.items():
            if count > 0:
                print(f"    {col}: {count} ({count/len(df_consolidated)*100:.2f}%)")
    
    # Guardar archivo consolidado
    output_file = output_dir / "data_129_152_gyro_consolidated.csv"
    df_consolidated.to_csv(output_file, index=False)
    
    print(f"\n✓ Archivo consolidado guardado:")
    print(f"  {output_file}")
    print(f"  Tamaño: {output_file.stat().st_size / 1024 / 1024:.2f} MB")
    
    # Mostrar primeras filas
    print("\n" + "="*70)
    print("PRIMERAS 10 FILAS")
    print("="*70)
    print(df_consolidated.head(10))
    
    print("\n" + "="*70)
    print("✓ CONSOLIDACIÓN COMPLETADA")
    print("="*70)


if __name__ == "__main__":
    consolidar_archivos_129_152()
