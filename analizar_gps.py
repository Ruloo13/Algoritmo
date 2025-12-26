"""
Script para analizar datos GPS crudos
"""

import pandas as pd
import numpy as np

# Cargar datos GPS
gps = pd.read_csv('data/raw/data_gps/data_105_128_gps.csv')

print("="*70)
print("ANÁLISIS DE DATOS GPS")
print("="*70)

print(f"\nTotal de muestras GPS: {len(gps)}")
print(f"\nPrimeras 10 filas:")
print(gps.head(10))

print(f"\nÚltimas 10 filas:")
print(gps.tail(10))

print("\n" + "="*70)
print("ESTADÍSTICAS")
print("="*70)

print(f"\nTimestamps:")
print(f"  Mínimo: {gps['timestamp'].min()}")
print(f"  Máximo: {gps['timestamp'].max()}")
print(f"  Duración: {(gps['timestamp'].max() - gps['timestamp'].min()) / 3600:.1f} horas")

print(f"\nLatitudes:")
print(f"  Mínimo: {gps['latitude'].min():.6f}°")
print(f"  Máximo: {gps['latitude'].max():.6f}°")
print(f"  Rango: {gps['latitude'].max() - gps['latitude'].min():.6f}°")

print(f"\nLongitudes:")
print(f"  Mínimo: {gps['longitude'].min():.6f}°")
print(f"  Máximo: {gps['longitude'].max():.6f}°")
print(f"  Rango: {gps['longitude'].max() - gps['longitude'].min():.6f}°")

# Calcular movimiento total
from validar_con_gps import haversine_distance

total_distance = 0.0
for i in range(len(gps) - 1):
    lat1 = gps.iloc[i]['latitude']
    lon1 = gps.iloc[i]['longitude']
    lat2 = gps.iloc[i + 1]['latitude']
    lon2 = gps.iloc[i + 1]['longitude']
    
    dist = haversine_distance(lat1, lon1, lat2, lon2)
    total_distance += dist

print(f"\n" + "="*70)
print("MOVIMIENTO TOTAL")
print("="*70)
print(f"Distancia total recorrida: {total_distance:.1f} metros")
print(f"Distancia total recorrida: {total_distance / 1000:.2f} km")

duration_hours = (gps['timestamp'].max() - gps['timestamp'].min()) / 3600
avg_speed_km_h = (total_distance / 1000) / duration_hours
print(f"\nVelocidad promedio: {avg_speed_km_h:.2f} km/h")

# Calcular velocidades por muestras consecutivas
print(f"\n" + "="*70)
print("ANÁLISIS DE VELOCIDADES INSTANTÁNEAS")
print("="*70)

velocities = []
for i in range(len(gps) - 1):
    lat1 = gps.iloc[i]['latitude']
    lon1 = gps.iloc[i]['longitude']
    t1 = gps.iloc[i]['timestamp']
    
    lat2 = gps.iloc[i + 1]['latitude']
    lon2 = gps.iloc[i + 1]['longitude']
    t2 = gps.iloc[i + 1]['timestamp']
    
    dist = haversine_distance(lat1, lon1, lat2, lon2)
    time_diff = t2 - t1
    
    if time_diff > 0:
        speed_m_s = dist / time_diff
        speed_km_h = speed_m_s * 3.6
        velocities.append(speed_km_h)

velocities = np.array(velocities)

print(f"\nVelocidades entre muestras consecutivas:")
print(f"  Media: {np.mean(velocities):.2f} km/h")
print(f"  Mediana: {np.median(velocities):.2f} km/h")
print(f"  Mínima: {np.min(velocities):.2f} km/h")
print(f"  Máxima: {np.max(velocities):.2f} km/h")
print(f"  Percentil 95: {np.percentile(velocities, 95):.2f} km/h")
print(f"  Percentil 99: {np.percentile(velocities, 99):.2f} km/h")

# Filtrar velocidades > 0
velocities_nonzero = velocities[velocities > 0.1]
print(f"\nVelocidades > 0.1 km/h (en movimiento):")
print(f"  Media: {np.mean(velocities_nonzero):.2f} km/h")
print(f"  Mediana: {np.median(velocities_nonzero):.2f} km/h")
print(f"  Máxima: {np.max(velocities_nonzero):.2f} km/h")

print(f"\nPorcentaje de tiempo en movimiento: {len(velocities_nonzero) / len(velocities) * 100:.1f}%")
