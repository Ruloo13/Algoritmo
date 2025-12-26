"""
Filtrar y consolidar archivos TXT de datalogger
===============================================

Lee todos los archivos .TXT de la carpeta data_txt,
extrae solo timestamp, aX, aY, aZ y los consolida en CSVs limpios.
"""

import pandas as pd
from pathlib import Path
import re

def filtrar_txt_a_csv(input_dir, output_dir):
    """
    Procesa todos los archivos TXT y genera CSVs filtrados.
    """
    print("="*70)
    print("FILTRADO Y CONSOLIDACIÓN DE ARCHIVOS TXT")
    print("="*70)
    
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Buscar todos los archivos TXT
    txt_files = sorted(list(input_path.glob('*.TXT')) + list(input_path.glob('*.txt')))
    
    if not txt_files:
        print(f"\n❌ No se encontraron archivos TXT en: {input_dir}")
        return
    
    print(f"\n📁 Encontrados {len(txt_files)} archivos TXT")
    print(f"📂 Directorio de entrada: {input_dir}")
    print(f"📂 Directorio de salida: {output_dir}")
    
    # Procesar cada archivo
    archivos_procesados = []
    total_filas = 0
    
    for i, txt_file in enumerate(txt_files, 1):
        print(f"\n[{i}/{len(txt_files)}] Procesando: {txt_file.name}")
        
        try:
            # Leer archivo
            df = pd.read_csv(txt_file)
            
            # Verificar que tenga las columnas necesarias
            required_cols = ['rtcTime', 'aX', 'aY', 'aZ']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                print(f"  ⚠️  Columnas faltantes: {missing_cols} - SALTANDO")
                continue
            
            # Filtrar solo las columnas necesarias
            df_filtrado = df[required_cols].copy()
            
            # Renombrar columna timestamp
            df_filtrado.rename(columns={'rtcTime': 'timestamp'}, inplace=True)
            
            # Limpiar valores NaN
            df_filtrado.dropna(inplace=True)
            
            if len(df_filtrado) == 0:
                print(f"  ⚠️  Sin datos válidos después de limpiar - SALTANDO")
                continue
            
            # Generar nombre de salida
            output_file = output_path / f"{txt_file.stem}_filtered.csv"
            
            # Guardar CSV
            df_filtrado.to_csv(output_file, index=False)
            
            print(f"  ✓ Guardado: {output_file.name}")
            print(f"    Filas: {len(df)} → {len(df_filtrado)}")
            
            archivos_procesados.append({
                'archivo': txt_file.name,
                'filas_original': len(df),
                'filas_filtrado': len(df_filtrado),
                'output': output_file.name
            })
            
            total_filas += len(df_filtrado)
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            continue
    
    # Resumen
    print("\n" + "="*70)
    print("✓ PROCESAMIENTO COMPLETADO")
    print("="*70)
    print(f"\n📊 Resumen:")
    print(f"  Archivos procesados: {len(archivos_procesados)}/{len(txt_files)}")
    print(f"  Total de filas filtradas: {total_filas:,}")
    print(f"  Archivos generados en: {output_dir}/")
    
    # Detalle
    if archivos_procesados:
        print(f"\n📋 Detalle de archivos:")
        for info in archivos_procesados:
            print(f"  • {info['archivo']} → {info['output']}")
            print(f"    {info['filas_original']:,} filas → {info['filas_filtrado']:,} filas")
    
    return archivos_procesados


def consolidar_csvs(csv_dir, output_file='data_consolidated.csv'):
    """
    Consolida todos los CSVs filtrados en un solo archivo.
    """
    print("\n" + "="*70)
    print("CONSOLIDACIÓN DE ARCHIVOS CSV")
    print("="*70)
    
    csv_path = Path(csv_dir)
    csv_files = sorted(list(csv_path.glob('*_filtered.csv')))
    
    if not csv_files:
        print(f"\n❌ No se encontraron archivos CSV filtrados en: {csv_dir}")
        return
    
    print(f"\n📁 Encontrados {len(csv_files)} archivos CSV filtrados")
    
    # Leer y concatenar todos los CSVs
    dfs = []
    total_filas = 0
    
    for i, csv_file in enumerate(csv_files, 1):
        print(f"  [{i}/{len(csv_files)}] Leyendo: {csv_file.name}...", end=' ')
        try:
            df = pd.read_csv(csv_file)
            dfs.append(df)
            total_filas += len(df)
            print(f"✓ {len(df):,} filas")
        except Exception as e:
            print(f"❌ ERROR: {e}")
    
    if not dfs:
        print("\n❌ No se pudieron leer archivos")
        return
    
    # Concatenar
    print(f"\n🔗 Consolidando {len(dfs)} archivos...")
    df_consolidated = pd.concat(dfs, ignore_index=True)
    
    # Ordenar por timestamp (si es posible)
    try:
        print(f"📅 Ordenando por timestamp...")
        df_consolidated.sort_values('timestamp', inplace=True)
        df_consolidated.reset_index(drop=True, inplace=True)
    except:
        print(f"⚠️  No se pudo ordenar por timestamp")
    
    # Guardar
    output_path = csv_path / output_file
    df_consolidated.to_csv(output_path, index=False)
    
    print(f"\n✓ Archivo consolidado guardado: {output_path}")
    print(f"  Total de filas: {len(df_consolidated):,}")
    
    # Mostrar rango temporal
    if len(df_consolidated) > 0:
        print(f"\n⏱️  Rango temporal:")
        print(f"  Primer timestamp: {df_consolidated['timestamp'].iloc[0]}")
        print(f"  Último timestamp: {df_consolidated['timestamp'].iloc[-1]}")
        
        # Estimar duración
        duracion_seg = len(df_consolidated) / 50  # Asumiendo 50 Hz
        duracion_min = duracion_seg / 60
        duracion_hr = duracion_min / 60
        
        print(f"\n📊 Duración estimada (a 50 Hz):")
        print(f"  {duracion_seg:.1f} segundos")
        print(f"  {duracion_min:.1f} minutos")
        print(f"  {duracion_hr:.2f} horas")
    
    print("\n" + "="*70)
    print("✓ CONSOLIDACIÓN COMPLETADA")
    print("="*70)
    
    return output_path


if __name__ == '__main__':
    # Paso 1: Filtrar TXT → CSV
    archivos = filtrar_txt_a_csv(
        input_dir='data/raw/data_txt',
        output_dir='data/raw/csv_filtered'
    )
    
    # Paso 2: Consolidar todos los CSV en uno solo
    if archivos:
        consolidar_csvs(
            csv_dir='data/raw/csv_filtered',
            output_file='data_consolidated.csv'
        )
