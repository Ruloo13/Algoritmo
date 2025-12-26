"""
Generador de Datos de Ejemplo
==============================

Genera un CSV de ejemplo con datos sintéticos de acelerómetro
para probar el algoritmo.
"""

import numpy as np
import pandas as pd
from pathlib import Path

# Configuración
SAMPLE_RATE = 50  # Hz
DURATION = 180  # segundos (3 minutos)
GRAVITY = 9.8  # m/s²

# Crear timestamps
n_samples = SAMPLE_RATE * DURATION
timestamps = np.linspace(0, DURATION, n_samples)

# Inicializar arrays
accel_x = np.zeros(n_samples)
accel_y = np.zeros(n_samples)
accel_z = np.zeros(n_samples)

# Vector de gravedad base (collar orientado con Z hacia abajo)
gravity_base = np.array([0.1, 0.05, GRAVITY])

print("Generando datos de ejemplo...")

# Generar diferentes comportamientos en segmentos
behaviors = []

# Segmento 1: RESTING (0-30 seg)
print("  Segmento 1: RESTING (0-30 seg)")
start_idx = 0
end_idx = 30 * SAMPLE_RATE
for i in range(start_idx, end_idx):
    # Casi sin movimiento, solo ruido pequeño
    noise = np.random.normal(0, 0.02, 3)
    acc = gravity_base + noise
    accel_x[i], accel_y[i], accel_z[i] = acc
    behaviors.append('RESTING')

# Segmento 2: RUMINATING (30-60 seg)
print("  Segmento 2: RUMINATING (30-60 seg)")
start_idx = 30 * SAMPLE_RATE
end_idx = 60 * SAMPLE_RATE
for i in range(start_idx, end_idx):
    # Movimientos pequeños y rítmicos verticales (masticación)
    t = (i - start_idx) / SAMPLE_RATE
    chewing = np.sin(2 * np.pi * 1.0 * t) * 0.15  # 1 Hz, amplitud pequeña
    noise = np.random.normal(0, 0.03, 3)
    acc = gravity_base + np.array([0, 0, chewing]) + noise
    accel_x[i], accel_y[i], accel_z[i] = acc
    behaviors.append('RUMINATING')

# Segmento 3: GRAZING (60-120 seg)
print("  Segmento 3: GRAZING (60-120 seg)")
start_idx = 60 * SAMPLE_RATE
end_idx = 120 * SAMPLE_RATE
for i in range(start_idx, end_idx):
    # Movimientos verticales de cabeza (arriba-abajo para arrancar pasto)
    t = (i - start_idx) / SAMPLE_RATE
    head_movement = np.sin(2 * np.pi * 0.4 * t) * 0.8  # 0.4 Hz, amplitud media-alta
    lateral = np.sin(2 * np.pi * 0.3 * t + 1.5) * 0.2  # Pequeño movimiento lateral
    noise = np.random.normal(0, 0.05, 3)
    acc = gravity_base + np.array([lateral, lateral * 0.5, head_movement]) + noise
    accel_x[i], accel_y[i], accel_z[i] = acc
    behaviors.append('GRAZING')

# Segmento 4: WALKING (120-150 seg)
print("  Segmento 4: WALKING (120-150 seg)")
start_idx = 120 * SAMPLE_RATE
end_idx = 150 * SAMPLE_RATE
for i in range(start_idx, end_idx):
    # Movimientos predominantemente horizontales (desplazamiento)
    t = (i - start_idx) / SAMPLE_RATE
    # Pasos: ~2 Hz
    step_x = np.sin(2 * np.pi * 2.0 * t) * 1.2
    step_y = np.sin(2 * np.pi * 2.0 * t + np.pi/2) * 1.0
    vertical = np.sin(2 * np.pi * 2.0 * t) * 0.4  # Pequeño movimiento vertical
    noise = np.random.normal(0, 0.1, 3)
    acc = gravity_base + np.array([step_x, step_y, vertical]) + noise
    accel_x[i], accel_y[i], accel_z[i] = acc
    behaviors.append('WALKING')

# Segmento 5: RESTING de nuevo (150-180 seg)
print("  Segmento 5: RESTING (150-180 seg)")
start_idx = 150 * SAMPLE_RATE
end_idx = 180 * SAMPLE_RATE
for i in range(start_idx, end_idx):
    noise = np.random.normal(0, 0.02, 3)
    acc = gravity_base + noise
    accel_x[i], accel_y[i], accel_z[i] = acc
    behaviors.append('RESTING')

# Crear DataFrame
data = pd.DataFrame({
    'timestamp': timestamps,
    'accel_x': accel_x,
    'accel_y': accel_y,
    'accel_z': accel_z
})

# Guardar CSV
output_dir = Path('data/raw')
output_dir.mkdir(parents=True, exist_ok=True)
output_file = output_dir / 'ejemplo_animal_001.csv'

data.to_csv(output_file, index=False)

print(f"\n✓ Archivo de ejemplo generado: {output_file}")
print(f"  Total de muestras: {n_samples}")
print(f"  Duración: {DURATION} segundos")
print(f"  Frecuencia: {SAMPLE_RATE} Hz")

# También guardar anotaciones de ground truth para validación
annotations = {}
for i, behavior in enumerate(behaviors[::SAMPLE_RATE]):  # Una cada segundo
    annotations[float(i)] = behavior

# Guardar anotaciones
annotations_file = output_dir / 'ejemplo_animal_001_annotations.json'
import json
with open(annotations_file, 'w') as f:
    json.dump(annotations, f, indent=2)

print(f"✓ Anotaciones guardadas: {annotations_file}")
print("\nPuedes probar el algoritmo con:")
print(f"  python main.py {output_file}")
