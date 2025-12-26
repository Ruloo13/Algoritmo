"""
Consolidar SOLO datos GPS de archivos 129-152
Asociando rtcDate+rtcTime con gps_Lat y gps_Long
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

def parse_timestamp(rtc_date: str, rtc_time: str) -> float:
    """Parsea timestamp en formato MM/DD/YYYY HH:MM:SS.cs"""
    try:
        time_parts = rtc_time.split('.')
        clean_time = '.'.join(time_parts[:2]) if len(time_parts) > 1 else rtc_time
        datetime_str = f"{rtc_date} {clean_time}"
        dt = datetime.strptime(datetime_str, "%m/%d/%Y %H:%M:%S.%f")
        return dt.timestamp()
    except:
        return np.nan

def main():
    print("="*70)
    print("CONSOLIDACIÓN DE GPS: dataLog 129-152")
    print("="*70)
    print()
    
    base_dir = Path("data/raw/data_txt")
    output_file = Path("data/raw/data_gps/data_129_152_gps.csv")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    start_file = 129
    end_file = 152
    
    print(f"Procesando archivos del {start_file} al {end_file}...")
    print("-"*70)
    
    all_data = []
    
    for file_num in range(start_file, end_file + 1):
        filename = f"dataLog{file_num:05d}.TXT"
        filepath = base_dir / filename
        
        if not filepath.exists():
            print(f"  ⚠️  {filename} no encontrado")
            continue
        
        print(f"  Procesando {filename}...", end='')
        
        try:
            # Leer archivo
            df = pd.read_csv(filepath, sep=',', skipinitialspace=True)
            
            # Verificar columnas necesarias
            required = ['rtcDate', 'rtcTime', 'gps_Lat', 'gps_Long']
            if not all(col in df.columns for col in required):
                print(f" ⚠️  Sin columnas GPS")
                continue
            
            # Extraer solo columnas GPS
            df_gps = df[['rtcDate', 'rtcTime', 'gps_Lat', 'gps_Long']].copy()
            
            # Convertir GPS a numérico
            df_gps['gps_Lat'] = pd.to_numeric(df_gps['gps_Lat'], errors='coerce')
            df_gps['gps_Long'] = pd.to_numeric(df_gps['gps_Long'], errors='coerce')
            
            # Crear timestamp
            df_gps['timestamp'] = df_gps.apply(
                lambda row: parse_timestamp(row['rtcDate'], row['rtcTime']), 
                axis=1
            )
            
            # Eliminar filas sin timestamp o GPS
            df_gps = df_gps.dropna(subset=['timestamp'])
            
            # Contar cuántas tienen GPS válido (no NaN)
            valid_gps = df_gps.dropna(subset=['gps_Lat', 'gps_Long'])
            
            if len(valid_gps) > 0:
                all_data.append(df_gps)
                print(f" ✓ {len(df_gps)} muestras ({len(valid_gps)} con GPS válido)")
            else:
                print(f" ⚠️  0 muestras con GPS válido")
                
        except Exception as e:
            print(f" ❌ Error: {e}")
            continue
    
    if not all_data:
        print("\n❌ No se pudo extraer ningún dato")
        return
    
    # Consolidar
    print("\n" + "-"*70)
    print("Consolidando datos...")
    
    df_all = pd.concat(all_data, ignore_index=True)
    df_all = df_all.sort_values('timestamp').reset_index(drop=True)
    
    # Estadísticas ANTES de filtrar
    total_samples = len(df_all)
    samples_with_gps = df_all[['gps_Lat', 'gps_Long']].notna().all(axis=1).sum()
    
    print(f"Total muestras: {total_samples:,}")
    print(f"Muestras con GPS: {samples_with_gps:,} ({samples_with_gps/total_samples*100:.1f}%)")
    
    # Normalizar coordenadas si están en formato raw
    if df_all['gps_Lat'].abs().mean() > 1000:
        print("  → Normalizando coordenadas (dividiendo por 10^7)...")
        df_all['gps_Lat'] = df_all['gps_Lat'] / 1e7
        df_all['gps_Long'] = df_all['gps_Long'] / 1e7
    
    # Guardar TODO (incluyendo muestras sin GPS válido)
    df_all = df_all[['timestamp', 'gps_Lat', 'gps_Long']]
    df_all.to_csv(output_file, index=False)
    
    # Resumen de datos con GPS válido
    df_valid = df_all.dropna(subset=['gps_Lat', 'gps_Long'])
    
    if len(df_valid) > 0:
        print("\n" + "="*70)
        print("RESUMEN - DATOS CON GPS VÁLIDO")
        print("="*70)
        print(f"Muestras con GPS válido: {len(df_valid):,}")
        
        duration = df_valid['timestamp'].max() - df_valid['timestamp'].min()
        print(f"Duración: {duration:.1f} segundos ({duration/3600:.1f} horas)")
        
        first_ts = datetime.fromtimestamp(df_valid['timestamp'].min())
        last_ts = datetime.fromtimestamp(df_valid['timestamp'].max())
        print(f"Desde: {first_ts.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Hasta: {last_ts.strftime('%Y-%m-%d %H:%M:%S')}")
        
        print(f"\nRango de coordenadas:")
        print(f"  Latitud:  {df_valid['gps_Lat'].min():.6f} → {df_valid['gps_Lat'].max():.6f}")
        print(f"  Longitud: {df_valid['gps_Long'].min():.6f} → {df_valid['gps_Long'].max():.6f}")
        
        # Primeras filas con GPS válido
        print("\n" + "="*70)
        print("PRIMERAS 10 MUESTRAS CON GPS VÁLIDO")
        print("="*70)
        print(df_valid.head(10).to_string(index=False))
    
    print("\n" + "="*70)
    print(f"✓ Archivo guardado: {output_file}")
    print(f"  Tamaño: {output_file.stat().st_size / 1024 / 1024:.2f} MB")
    print("="*70)

if __name__ == "__main__":
    main()
