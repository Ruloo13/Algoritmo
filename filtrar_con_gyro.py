#!/usr/bin/env python3
"""
Script para extraer datos de acelerómetro + giroscopio desde archivos TXT
Extrae: timestamp (Unix), aX, aY, aZ, gX, gY, gZ
"""

import pandas as pd
import sys
from pathlib import Path
from datetime import datetime


def parse_timestamp(date_str: str, time_str: str) -> float:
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
        # Parsear
        dt = datetime.strptime(datetime_str, "%m/%d/%Y %H:%M:%S.%f")
        # Convertir a timestamp Unix
        return dt.timestamp()
    except Exception as e:
        print(f"Error parseando fecha/hora: {date_str} {time_str} - {e}")
        return None


def filtrar_archivo_con_gyro(input_path, output_path):
    """
    Extrae timestamp Unix y datos de acelerómetro + giroscopio desde archivo TXT
    
    Args:
        input_path: Ruta al archivo .TXT original
        output_path: Ruta donde guardar el CSV filtrado
    """
    print(f"\nProcesando: {input_path.name}")
    
    # Leer archivo con todas las columnas
    df = pd.read_csv(input_path, sep=',')
    
    # Verificar que tiene las columnas necesarias
    required_cols = ['rtcDate', 'rtcTime', 'aX', 'aY', 'aZ', 'gX', 'gY', 'gZ']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        print(f"❌ Error: Faltan columnas {missing_cols}")
        return False
    
    # Crear timestamp Unix
    df['timestamp'] = df.apply(
        lambda row: parse_timestamp(row['rtcDate'], row['rtcTime']),
        axis=1
    )
    
    # Filtrar filas con timestamp válido
    df = df[df['timestamp'].notna()].copy()
    
    # Extraer solo las columnas necesarias
    df_filtered = df[['timestamp', 'aX', 'aY', 'aZ', 'gX', 'gY', 'gZ']].copy()
    
    # Renombrar columnas a formato estándar del pipeline
    df_filtered = df_filtered.rename(columns={
        'aX': 'accel_x',
        'aY': 'accel_y',
        'aZ': 'accel_z',
        'gX': 'gyro_x',
        'gY': 'gyro_y',
        'gZ': 'gyro_z'
    })
    
    # Guardar CSV filtrado
    df_filtered.to_csv(output_path, index=False)
    
    print(f"✓ Guardado: {output_path.name} ({len(df_filtered)} filas)")
    return True

def procesar_rango_archivos(inicio, fin, input_dir, output_dir):
    """
    Procesa un rango de archivos dataLog
    
    Args:
        inicio: Número inicial (ej: 105)
        fin: Número final (ej: 128)
        input_dir: Directorio con archivos TXT
        output_dir: Directorio para guardar CSV filtrados
    """
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    procesados = 0
    errores = 0
    
    print(f"\n{'='*70}")
    print(f"FILTRADO DE ARCHIVOS CON GIROSCOPIO")
    print(f"{'='*70}")
    print(f"Rango: dataLog00{inicio} - dataLog00{fin}")
    print(f"Input: {input_dir}")
    print(f"Output: {output_dir}")
    
    for i in range(inicio, fin + 1):
        # Generar nombres de archivo
        input_filename = f"dataLog00{i}.TXT"
        output_filename = f"dataLog00{i}_gyro.csv"
        
        input_path = input_dir / input_filename
        output_path = output_dir / output_filename
        
        if not input_path.exists():
            print(f"⚠️  Archivo no encontrado: {input_filename}")
            errores += 1
            continue
        
        if filtrar_archivo_con_gyro(input_path, output_path):
            procesados += 1
        else:
            errores += 1
    
    print(f"\n{'='*70}")
    print(f"✓ PROCESAMIENTO COMPLETADO")
    print(f"{'='*70}")
    print(f"Archivos procesados: {procesados}")
    print(f"Errores: {errores}")
    print(f"Archivos guardados en: {output_dir}")
    
    return procesados, errores

def consolidar_archivos(inicio, fin, input_dir, output_path):
    """
    Consolida múltiples archivos CSV en uno solo
    
    Args:
        inicio: Número inicial
        fin: Número final
        input_dir: Directorio con archivos CSV individuales
        output_path: Ruta del archivo consolidado
    """
    input_dir = Path(input_dir)
    output_path = Path(output_path)
    
    print(f"\n{'='*70}")
    print(f"CONSOLIDACIÓN DE ARCHIVOS")
    print(f"{'='*70}")
    
    dfs = []
    for i in range(inicio, fin + 1):
        filename = f"dataLog00{i}_gyro.csv"
        filepath = input_dir / filename
        
        if not filepath.exists():
            print(f"⚠️  Saltando: {filename} (no encontrado)")
            continue
        
        df = pd.read_csv(filepath)
        dfs.append(df)
        print(f"✓ Cargado: {filename} ({len(df)} filas)")
    
    if not dfs:
        print("❌ No se encontraron archivos para consolidar")
        return False
    
    # Concatenar todos los DataFrames
    df_consolidated = pd.concat(dfs, ignore_index=True)
    
    # Guardar archivo consolidado
    df_consolidated.to_csv(output_path, index=False)
    
    duracion_horas = len(df_consolidated) / 10 / 3600
    
    print(f"\n{'='*70}")
    print(f"✓ CONSOLIDACIÓN COMPLETADA")
    print(f"{'='*70}")
    print(f"Total de archivos: {len(dfs)}")
    print(f"Total de filas: {len(df_consolidated):,}")
    print(f"Duración: {duracion_horas:.2f} horas")
    print(f"Archivo guardado: {output_path}")
    
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso:")
        print("  1. Filtrar archivos individuales:")
        print("     python filtrar_con_gyro.py <inicio> <fin>")
        print("     Ejemplo: python filtrar_con_gyro.py 105 128")
        print()
        print("  2. Solo consolidar archivos existentes:")
        print("     python filtrar_con_gyro.py --consolidar <inicio> <fin>")
        print("     Ejemplo: python filtrar_con_gyro.py --consolidar 105 128")
        sys.exit(1)
    
    # Directorios por defecto
    input_dir = Path("data/raw/data_txt")
    output_dir = Path("data/raw/data_gyro")
    
    # Modo consolidación
    if sys.argv[1] == "--consolidar":
        if len(sys.argv) < 4:
            print("Error: Faltan argumentos inicio y fin")
            sys.exit(1)
        
        inicio = int(sys.argv[2])
        fin = int(sys.argv[3])
        output_filename = f"data_{inicio}_{fin}_gyro_consolidated.csv"
        output_path = output_dir / output_filename
        
        consolidar_archivos(inicio, fin, output_dir, output_path)
    
    # Modo filtrado + consolidación
    else:
        if len(sys.argv) < 3:
            print("Error: Faltan argumentos inicio y fin")
            sys.exit(1)
        
        inicio = int(sys.argv[1])
        fin = int(sys.argv[2])
        
        # Paso 1: Filtrar archivos
        procesados, errores = procesar_rango_archivos(inicio, fin, input_dir, output_dir)
        
        if procesados > 0:
            # Paso 2: Consolidar automáticamente
            print("\n")
            output_filename = f"data_{inicio}_{fin}_gyro_consolidated.csv"
            output_path = output_dir / output_filename
            consolidar_archivos(inicio, fin, output_dir, output_path)
