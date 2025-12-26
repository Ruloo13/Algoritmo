"""
Análisis detallado de WALKING vs velocidad GPS
"""

import pandas as pd
import numpy as np
from pathlib import Path

def main():
    print("="*80)
    print("ANÁLISIS DETALLADO: WALKING vs GPS")
    print("="*80)
    print()
    
    # Cargar datos correlacionados
    datos_file = Path("results/validacion_gps/datos_correlacionados_gps.csv")
    
    if not datos_file.exists():
        print(f"❌ No se encontró: {datos_file}")
        return
    
    df = pd.read_csv(datos_file)
    
    print(f"Total ventanas con GPS: {len(df):,}")
    print()
    
    # Análisis por comportamiento
    print("="*80)
    print("DISTRIBUCIÓN DE VELOCIDADES POR COMPORTAMIENTO")
    print("="*80)
    print()
    
    behaviors = ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']
    
    for behavior in behaviors:
        df_b = df[df['behavior'] == behavior]
        if len(df_b) == 0:
            continue
        
        velocities = df_b['speed_m_s']
        
        print(f"{behavior}:")
        print(f"  Ventanas: {len(df_b)}")
        print(f"  Velocidad (m/s):")
        print(f"    Media: {velocities.mean():.3f}")
        print(f"    Mediana: {velocities.median():.3f}")
        print(f"    Percentil 25: {velocities.quantile(0.25):.3f}")
        print(f"    Percentil 75: {velocities.quantile(0.75):.3f}")
        print(f"    Percentil 90: {velocities.quantile(0.90):.3f}")
        print(f"    Percentil 95: {velocities.quantile(0.95):.3f}")
        print(f"    Máximo: {velocities.max():.3f}")
        print(f"  Velocidad (km/h):")
        print(f"    Media: {velocities.mean()*3.6:.2f}")
        print(f"    Máxima: {velocities.max()*3.6:.2f}")
        print()
    
    print("="*80)
    print("ANÁLISIS ESPECÍFICO DE WALKING")
    print("="*80)
    print()
    
    df_walk = df[df['behavior'] == 'WALKING'].copy()
    
    # Categorizar velocidades
    df_walk['vel_category'] = pd.cut(
        df_walk['speed_m_s'],
        bins=[0, 0.1, 0.3, 0.5, 0.7, 1.0, 10.0],
        labels=['Muy bajo (<0.1 m/s)', 'Bajo (0.1-0.3 m/s)', 'Medio (0.3-0.5 m/s)', 
                'Alto (0.5-0.7 m/s)', 'Muy alto (0.7-1.0 m/s)', 'Extremo (>1.0 m/s)']
    )
    
    print("Distribución de velocidades en WALKING:")
    print("-"*80)
    
    for category in df_walk['vel_category'].cat.categories:
        count = (df_walk['vel_category'] == category).sum()
        pct = count / len(df_walk) * 100
        print(f"  {category:30s}: {count:4d} ventanas ({pct:5.1f}%)")
    
    print()
    
    # Velocidad típica de caminata humana/animal
    print("REFERENCIA:")
    print("  • Vaca parada/muy lenta: < 0.2 m/s (< 0.7 km/h)")
    print("  • Vaca pastoreo activo: 0.2-0.4 m/s (0.7-1.4 km/h)")
    print("  • Vaca caminata lenta: 0.5-0.8 m/s (1.8-2.9 km/h)")
    print("  • Vaca caminata normal: 0.8-1.2 m/s (2.9-4.3 km/h)")
    print()
    
    # Contar cuántos WALKING son realmente caminata
    slow_walking = (df_walk['speed_m_s'] < 0.5).sum()
    medium_walking = ((df_walk['speed_m_s'] >= 0.5) & (df_walk['speed_m_s'] < 0.8)).sum()
    true_walking = (df_walk['speed_m_s'] >= 0.8).sum()
    
    print("CLASIFICACIÓN DE WALKING:")
    print("-"*80)
    print(f"  Falsos positivos (< 0.5 m/s):    {slow_walking:4d} ({slow_walking/len(df_walk)*100:5.1f}%)")
    print(f"  Caminata lenta (0.5-0.8 m/s):    {medium_walking:4d} ({medium_walking/len(df_walk)*100:5.1f}%)")
    print(f"  Caminata real (> 0.8 m/s):       {true_walking:4d} ({true_walking/len(df_walk)*100:5.1f}%)")
    print()
    
    # Comparar con otros comportamientos
    print("="*80)
    print("COMPARACIÓN: ¿Cuántos WALKING tienen velocidad similar a otros comportamientos?")
    print("="*80)
    print()
    
    # Velocidades de referencia
    resting_median = df[df['behavior'] == 'RESTING']['speed_m_s'].median()
    grazing_median = df[df['behavior'] == 'GRAZING']['speed_m_s'].median()
    
    print(f"Mediana RESTING: {resting_median:.3f} m/s ({resting_median*3.6:.2f} km/h)")
    print(f"Mediana GRAZING: {grazing_median:.3f} m/s ({grazing_median*3.6:.2f} km/h)")
    print()
    
    # ¿Cuántos WALKING están por debajo de la mediana de GRAZING?
    walk_like_rest = (df_walk['speed_m_s'] <= resting_median).sum()
    walk_like_graze = ((df_walk['speed_m_s'] > resting_median) & 
                       (df_walk['speed_m_s'] <= grazing_median)).sum()
    walk_faster_graze = (df_walk['speed_m_s'] > grazing_median).sum()
    
    print("WALKING clasificado con velocidad de:")
    print(f"  Similar a RESTING (≤ {resting_median:.3f} m/s):     {walk_like_rest:4d} ({walk_like_rest/len(df_walk)*100:5.1f}%)")
    print(f"  Similar a GRAZING ({resting_median:.3f}-{grazing_median:.3f} m/s): {walk_like_graze:4d} ({walk_like_graze/len(df_walk)*100:5.1f}%)")
    print(f"  Más rápido que GRAZING (> {grazing_median:.3f} m/s):  {walk_faster_graze:4d} ({walk_faster_graze/len(df_walk)*100:5.1f}%)")
    print()
    
    # Conclusión
    print("="*80)
    print("CONCLUSIÓN")
    print("="*80)
    print()
    
    total_false = walk_like_rest + walk_like_graze
    pct_false = total_false / len(df_walk) * 100
    
    if pct_false > 70:
        print(f"⚠️  PROBLEMA DETECTADO: {pct_false:.1f}% de WALKING tiene velocidad muy baja")
        print(f"   Esto sugiere sobre-clasificación masiva de WALKING")
        print(f"   Recomendación: Ajustar umbrales del algoritmo")
    elif pct_false > 50:
        print(f"⚠️  ADVERTENCIA: {pct_false:.1f}% de WALKING tiene velocidad baja")
        print(f"   Hay sobre-clasificación moderada de WALKING")
    else:
        print(f"✓  ACEPTABLE: Solo {pct_false:.1f}% de WALKING tiene velocidad baja")
    
    print()
    print(f"Tasa de detección correcta: {walk_faster_graze/len(df_walk)*100:.1f}%")
    print()
    
    print("="*80)
    print("✓ ANÁLISIS COMPLETADO")
    print("="*80)

if __name__ == "__main__":
    main()
