"""
Comparación de dos días de datos procesados con recalibración adaptativa
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

def load_results(filepath):
    """Carga resultados y extrae estadísticas"""
    df = pd.read_csv(filepath)
    
    # Contar clasificaciones
    counts = df['behavior'].value_counts()
    total = len(df)
    
    stats = {}
    for behavior in ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']:
        count = counts.get(behavior, 0)
        percentage = (count / total * 100) if total > 0 else 0
        duration_sec = count * 15.0  # 15 seg por ventana
        stats[behavior] = {
            'count': count,
            'percentage': percentage,
            'duration_sec': duration_sec,
            'duration_hours': duration_sec / 3600
        }
    
    # Estadísticas de giroscopio
    gyro_stats = {
        'mean_rotation': df['gyro_rotation_total_mean'].mean(),
        'std_rotation': df['gyro_rotation_total_mean'].std(),
        'max_rotation': df['gyro_rotation_total_mean'].max()
    }
    
    # Estadísticas de acelerómetro
    accel_stats = {
        'mean_variance': df['var_total'].mean(),
        'std_variance': df['var_total'].std()
    }
    
    # Timestamp info
    first_ts = datetime.fromtimestamp(df['timestamp'].min())
    last_ts = datetime.fromtimestamp(df['timestamp'].max() + 15)  # +15 seg por duración ventana
    duration_hours = (df['timestamp'].max() - df['timestamp'].min() + 15) / 3600
    
    return {
        'stats': stats,
        'gyro_stats': gyro_stats,
        'accel_stats': accel_stats,
        'total_windows': total,
        'first_timestamp': first_ts,
        'last_timestamp': last_ts,
        'duration_hours': duration_hours,
        'filepath': filepath
    }

def print_comparison(data1, data2):
    """Imprime comparación detallada entre dos datasets"""
    
    print("="*90)
    print("COMPARACIÓN DE DOS DÍAS DE DATOS - RECALIBRACIÓN ADAPTATIVA (12h)")
    print("="*90)
    print()
    
    # Info de archivos
    print("DATASET 1 (105-128):")
    print(f"  Archivo: {data1['filepath']}")
    print(f"  Período: {data1['first_timestamp'].strftime('%Y-%m-%d %H:%M')} → {data1['last_timestamp'].strftime('%Y-%m-%d %H:%M')}")
    print(f"  Duración: {data1['duration_hours']:.1f} horas")
    print(f"  Ventanas: {data1['total_windows']:,}")
    print()
    
    print("DATASET 2 (129-152):")
    print(f"  Archivo: {data2['filepath']}")
    print(f"  Período: {data2['first_timestamp'].strftime('%Y-%m-%d %H:%M')} → {data2['last_timestamp'].strftime('%Y-%m-%d %H:%M')}")
    print(f"  Duración: {data2['duration_hours']:.1f} horas")
    print(f"  Ventanas: {data2['total_windows']:,}")
    print()
    
    print("="*90)
    print("DISTRIBUCIÓN DE COMPORTAMIENTOS")
    print("="*90)
    print()
    
    # Tabla comparativa
    print(f"{'Comportamiento':<15} {'Dataset 1':<25} {'Dataset 2':<25} {'Diferencia':<15}")
    print("-"*90)
    
    behaviors = ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']
    
    for behavior in behaviors:
        s1 = data1['stats'][behavior]
        s2 = data2['stats'][behavior]
        
        diff_pct = s2['percentage'] - s1['percentage']
        diff_sign = "+" if diff_pct > 0 else ""
        
        line = f"{behavior:<15} "
        line += f"{s1['count']:4d} ({s1['percentage']:5.1f}%)    "
        line += f"{s2['count']:4d} ({s2['percentage']:5.1f}%)    "
        line += f"{diff_sign}{diff_pct:+5.1f}%"
        
        print(line)
    
    print()
    print("="*90)
    print("HORAS POR COMPORTAMIENTO")
    print("="*90)
    print()
    
    print(f"{'Comportamiento':<15} {'Dataset 1 (horas)':<20} {'Dataset 2 (horas)':<20} {'Diferencia':<15}")
    print("-"*90)
    
    for behavior in behaviors:
        s1 = data1['stats'][behavior]
        s2 = data2['stats'][behavior]
        
        diff_hours = s2['duration_hours'] - s1['duration_hours']
        diff_sign = "+" if diff_hours > 0 else ""
        
        line = f"{behavior:<15} "
        line += f"{s1['duration_hours']:5.1f}h ({s1['percentage']:4.1f}%)     "
        line += f"{s2['duration_hours']:5.1f}h ({s2['percentage']:4.1f}%)     "
        line += f"{diff_sign}{diff_hours:+5.1f}h"
        
        print(line)
    
    print()
    print("="*90)
    print("ESTADÍSTICAS DE SENSORES")
    print("="*90)
    print()
    
    # Giroscopio
    print("GIROSCOPIO (Velocidad de Rotación):")
    print(f"  {'Métrica':<25} {'Dataset 1':<20} {'Dataset 2':<20}")
    print(f"  {'-'*65}")
    print(f"  {'Media':<25} {data1['gyro_stats']['mean_rotation']:6.2f} deg/s       {data2['gyro_stats']['mean_rotation']:6.2f} deg/s")
    print(f"  {'Desviación estándar':<25} {data1['gyro_stats']['std_rotation']:6.2f} deg/s       {data2['gyro_stats']['std_rotation']:6.2f} deg/s")
    print(f"  {'Máximo':<25} {data1['gyro_stats']['max_rotation']:6.2f} deg/s       {data2['gyro_stats']['max_rotation']:6.2f} deg/s")
    print()
    
    # Acelerómetro
    print("ACELERÓMETRO (Varianza Total):")
    print(f"  {'Métrica':<25} {'Dataset 1':<20} {'Dataset 2':<20}")
    print(f"  {'-'*65}")
    print(f"  {'Media':<25} {data1['accel_stats']['mean_variance']:8.1f}           {data2['accel_stats']['mean_variance']:8.1f}")
    print(f"  {'Desviación estándar':<25} {data1['accel_stats']['std_variance']:8.1f}           {data2['accel_stats']['std_variance']:8.1f}")
    print()
    
    print("="*90)
    print("ANÁLISIS")
    print("="*90)
    print()
    
    # Calcular diferencias significativas
    diffs = []
    for behavior in behaviors:
        diff_pct = abs(data2['stats'][behavior]['percentage'] - data1['stats'][behavior]['percentage'])
        if diff_pct > 5.0:  # Diferencia significativa > 5%
            diffs.append((behavior, diff_pct))
    
    if diffs:
        print("Diferencias significativas (>5%):")
        for behavior, diff in sorted(diffs, key=lambda x: x[1], reverse=True):
            s1_pct = data1['stats'][behavior]['percentage']
            s2_pct = data2['stats'][behavior]['percentage']
            direction = "aumentó" if s2_pct > s1_pct else "disminuyó"
            print(f"  • {behavior}: {direction} {diff:.1f}% ({s1_pct:.1f}% → {s2_pct:.1f}%)")
    else:
        print("✓ No hay diferencias significativas (>5%) entre ambos datasets")
        print("  Los comportamientos son consistentes entre ambos días")
    
    print()
    
    # Calcular promedios
    avg_stats = {}
    for behavior in behaviors:
        avg_pct = (data1['stats'][behavior]['percentage'] + data2['stats'][behavior]['percentage']) / 2
        avg_hours = (data1['stats'][behavior]['duration_hours'] + data2['stats'][behavior]['duration_hours']) / 2
        avg_stats[behavior] = {'percentage': avg_pct, 'hours': avg_hours}
    
    print("Promedio de ambos días (48 horas totales):")
    print("-"*90)
    for behavior in behaviors:
        pct = avg_stats[behavior]['percentage']
        hours = avg_stats[behavior]['hours']
        print(f"  {behavior:<15}: {pct:5.1f}%  ({hours:5.1f}h por día)")
    
    print()
    print("="*90)
    print("✓ COMPARACIÓN COMPLETADA")
    print("="*90)

def main():
    results_dir = Path("results")
    
    # Cargar ambos datasets
    file1 = results_dir / "data_105_128_gyro_consolidated_results.csv"
    file2 = results_dir / "data_129_152_gyro_consolidated_results.csv"
    
    if not file1.exists():
        print(f"❌ No se encontró: {file1}")
        return
    
    if not file2.exists():
        print(f"❌ No se encontró: {file2}")
        return
    
    print("Cargando datasets...")
    data1 = load_results(file1)
    data2 = load_results(file2)
    
    print_comparison(data1, data2)

if __name__ == "__main__":
    main()
