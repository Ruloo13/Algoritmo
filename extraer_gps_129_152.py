"""
Extrae datos GPS del dataLog 129-152 para validación de clasificaciones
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
    print("EXTRACCIÓN DE GPS: dataLog 129-152")
    print("="*70)
    
    base_dir = Path("data/raw/data_txt")
    output_file = Path("data/raw/data_gps/data_129_152_gps.csv")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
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
        
        print(f"  Procesando {filename}...", end='')
        
        try:
            df = pd.read_csv(filepath, sep=',', skipinitialspace=True)
            
            # Verificar columnas GPS
            gps_cols = ['rtcDate', 'rtcTime', 'gps_Time', 'gps_Lat', 'gps_Long']
            if not all(col in df.columns for col in gps_cols):
                print(f" ⚠️  Sin columnas GPS")
                continue
            
            # Crear timestamp
            df['timestamp'] = df.apply(lambda row: parse_timestamp(row['rtcDate'], row['rtcTime']), axis=1)
            
            # Filtrar solo muestras con GPS válido
            df_gps = df[['timestamp', 'gps_Time', 'gps_Lat', 'gps_Long']].copy()
            df_gps = df_gps.dropna(subset=['timestamp', 'gps_Lat', 'gps_Long'])
            
            # Convertir GPS a numérico
            df_gps['gps_Lat'] = pd.to_numeric(df_gps['gps_Lat'], errors='coerce')
            df_gps['gps_Long'] = pd.to_numeric(df_gps['gps_Long'], errors='coerce')
            
            # Filtrar coordenadas inválidas (valor absoluto muy grande indica error)
            df_gps = df_gps[(df_gps['gps_Lat'].abs() < 90) & (df_gps['gps_Long'].abs() < 180)]
            
            if len(df_gps) > 0:
                dataframes.append(df_gps)
                print(f" ✓ {len(df_gps)} muestras GPS")
            else:
                print(f" ⚠️  Sin datos GPS válidos")
                
        except Exception as e:
            print(f" ❌ Error: {e}")
            continue
    
    if not dataframes:
        print("\n❌ No se pudo extraer ningún dato GPS")
        return
    
    # Consolidar
    print("\n" + "-"*70)
    print("Consolidando datos GPS...")
    
    df_gps = pd.concat(dataframes, ignore_index=True)
    df_gps = df_gps.sort_values('timestamp').reset_index(drop=True)
    
    # Normalizar coordenadas (dividir por 10^7 si es necesario)
    if df_gps['gps_Lat'].abs().mean() > 1000:
        print("  ⚠️  Coordenadas en formato raw - normalizando...")
        df_gps['gps_Lat'] = df_gps['gps_Lat'] / 1e7
        df_gps['gps_Long'] = df_gps['gps_Long'] / 1e7
    
    # Guardar
    df_gps.to_csv(output_file, index=False)
    
    # Resumen
    print("\n" + "="*70)
    print("RESUMEN")
    print("="*70)
    print(f"Archivos procesados: {len(dataframes)}/{end_file - start_file + 1}")
    print(f"Total de muestras GPS: {len(df_gps):,}")
    
    duration = df_gps['timestamp'].max() - df_gps['timestamp'].min()
    print(f"Duración: {duration:.1f} segundos ({duration/3600:.1f} horas)")
    
    first_ts = datetime.fromtimestamp(df_gps['timestamp'].min())
    last_ts = datetime.fromtimestamp(df_gps['timestamp'].max())
    print(f"Desde: {first_ts.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Hasta: {last_ts.strftime('%Y-%m-%d %H:%M:%S')}")
    
    print(f"\n✓ Archivo GPS guardado:")
    print(f"  {output_file}")
    print(f"  Tamaño: {output_file.stat().st_size / 1024 / 1024:.2f} MB")
    
    # Mostrar primeras filas
    print("\n" + "="*70)
    print("PRIMERAS 10 FILAS")
    print("="*70)
    print(df_gps.head(10).to_string(index=False))
    
    print("\n" + "="*70)
    print("✓ EXTRACCIÓN COMPLETADA")
    print("="*70)

if __name__ == "__main__":
    main()
