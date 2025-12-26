"""
Análisis detallado de velocidades GPS por comportamiento
"""

import pandas as pd
import numpy as np

# Cargar datos correlacionados
df = pd.read_csv('results/validacion_gps/datos_correlacionados_gps.csv')

print("="*70)
print("ANÁLISIS DETALLADO DE VELOCIDADES GPS")
print("="*70)

behaviors = ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']

for behavior in behaviors:
    df_behavior = df[df['behavior'] == behavior]
    
    if len(df_behavior) == 0:
        continue
    
    velocities_km_h = df_behavior['speed_km_h'].values
    
    print(f"\n{behavior} ({len(df_behavior)} ventanas):")
    print(f"  Media: {np.mean(velocities_km_h):.3f} km/h")
    print(f"  Mediana: {np.median(velocities_km_h):.3f} km/h")
    print(f"  Mínima: {np.min(velocities_km_h):.3f} km/h")
    print(f"  Máxima: {np.max(velocities_km_h):.3f} km/h")
    print(f"  Desv. estándar: {np.std(velocities_km_h):.3f} km/h")
    print(f"  Percentil 25: {np.percentile(velocities_km_h, 25):.3f} km/h")
    print(f"  Percentil 50: {np.percentile(velocities_km_h, 50):.3f} km/h")
    print(f"  Percentil 75: {np.percentile(velocities_km_h, 75):.3f} km/h")
    print(f"  Percentil 90: {np.percentile(velocities_km_h, 90):.3f} km/h")
    print(f"  Percentil 95: {np.percentile(velocities_km_h, 95):.3f} km/h")

print("\n" + "="*70)
print("ANÁLISIS DE TODAS LAS VELOCIDADES GPS")
print("="*70)

all_velocities = df['speed_km_h'].values
print(f"\nTotal de ventanas con GPS: {len(all_velocities)}")
print(f"Velocidad media global: {np.mean(all_velocities):.3f} km/h")
print(f"Velocidad mediana global: {np.median(all_velocities):.3f} km/h")
print(f"Velocidad máxima: {np.max(all_velocities):.3f} km/h")

print("\nDistribución por rangos de velocidad:")
ranges = [
    (0, 0.5, "Muy bajo (0-0.5 km/h)"),
    (0.5, 1.0, "Bajo (0.5-1.0 km/h)"),
    (1.0, 1.5, "Medio-bajo (1.0-1.5 km/h)"),
    (1.5, 2.0, "Medio (1.5-2.0 km/h)"),
    (2.0, 3.0, "Medio-alto (2.0-3.0 km/h)"),
    (3.0, 5.0, "Alto (3.0-5.0 km/h)"),
    (5.0, 100.0, "Muy alto (>5.0 km/h)")
]

for min_v, max_v, label in ranges:
    count = np.sum((all_velocities >= min_v) & (all_velocities < max_v))
    pct = count / len(all_velocities) * 100
    print(f"  {label}: {count} ventanas ({pct:.1f}%)")

print("\n" + "="*70)
print("VELOCIDADES > 2 km/h (CAMINATA REAL)")
print("="*70)

df_walking_real = df[df['speed_km_h'] > 2.0]
print(f"\nVentanas con velocidad > 2 km/h: {len(df_walking_real)}")

if len(df_walking_real) > 0:
    print(f"\nComportamientos clasificados en estas ventanas:")
    for behavior in behaviors:
        count = np.sum(df_walking_real['behavior'] == behavior)
        pct = count / len(df_walking_real) * 100
        print(f"  {behavior}: {count} ({pct:.1f}%)")
    
    print(f"\nVelocidades de estas ventanas:")
    velocities_real_walking = df_walking_real['speed_km_h'].values
    print(f"  Media: {np.mean(velocities_real_walking):.3f} km/h")
    print(f"  Mediana: {np.median(velocities_real_walking):.3f} km/h")
    print(f"  Máxima: {np.max(velocities_real_walking):.3f} km/h")

print("\n" + "="*70)
print("CONCLUSIÓN")
print("="*70)

walking_speeds = df[df['behavior'] == 'WALKING']['speed_km_h'].values
if len(walking_speeds) > 0:
    pct_below_2 = np.sum(walking_speeds < 2.0) / len(walking_speeds) * 100
    print(f"\nDe las ventanas clasificadas como WALKING:")
    print(f"  {pct_below_2:.1f}% tienen velocidad GPS < 2 km/h (NO es caminata real)")
    print(f"  {100-pct_below_2:.1f}% tienen velocidad GPS ≥ 2 km/h (posible caminata real)")
    
    print(f"\n⚠️ El algoritmo está sobre-clasificando WALKING")
    print(f"   La mayoría de WALKING tiene velocidad de pastoreo, no caminata")
