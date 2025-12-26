"""
Configuración del Algoritmo con Giroscopio
==========================================

Este archivo extiende config.py agregando parámetros específicos para el giroscopio.
Los umbrales del acelerómetro se heredan de config.py y se mantienen inalterados.
"""

from src.config import *

# === NOMBRES DE COLUMNAS CSV CON GIROSCOPIO ===
CSV_COLUMN_GYRO_X = 'gyro_x'
CSV_COLUMN_GYRO_Y = 'gyro_y'
CSV_COLUMN_GYRO_Z = 'gyro_z'

# === PARÁMETROS DE GIROSCOPIO ===
# Unidades: grados por segundo (deg/s)
GYRO_SAMPLE_RATE = SAMPLE_RATE  # Heredado: 10 Hz

# === UMBRALES DE ROTACIÓN PARA RUMIA ===
# La rumia se caracteriza por movimientos rítmicos de cabeza (masticación)
GYRO_RUMINATING_MIN = 5.0  # velocidad angular mínima para considerar masticación (deg/s)
GYRO_RUMINATING_MAX = 50.0  # velocidad angular máxima para rumia (movimientos suaves, no bruscos)
GYRO_RUMINATING_VARIANCE_MIN = 10.0  # varianza mínima de rotación (patrón rítmico)
GYRO_RUMINATING_VARIANCE_MAX = 500.0  # varianza máxima (no muy errático)

# Frecuencia esperada de masticación
GYRO_RUMINATING_FREQ_MIN = 0.5  # Hz (30 masticaciones/minuto)
GYRO_RUMINATING_FREQ_MAX = 2.0  # Hz (120 masticaciones/minuto)

# === UMBRALES DE ROTACIÓN PARA PASTOREO ===
# El pastoreo implica movimientos de cabeza arriba/abajo mientras come
GYRO_GRAZING_VERTICAL_MIN = 8.0  # rotación vertical mínima (deg/s)
GYRO_GRAZING_VERTICAL_MAX = 80.0  # rotación vertical máxima
GYRO_GRAZING_PATTERN_RATIO = 1.5  # ratio rotación vertical/horizontal mínimo

# === UMBRALES DE ROTACIÓN PARA CAMINATA ===
# La caminata tiene un patrón rítmico de rotación del cuerpo
GYRO_WALKING_MIN = 15.0  # velocidad angular mínima para caminata (deg/s)
GYRO_WALKING_VARIANCE_MIN = 100.0  # varianza mínima (movimiento dinámico)
GYRO_WALKING_RHYTHM_THRESHOLD = 0.6  # correlación mínima para detectar ritmo (0-1)

# Frecuencia esperada de paso
GYRO_WALKING_FREQ_MIN = 0.3  # Hz (~18 pasos/minuto - caminata lenta)
GYRO_WALKING_FREQ_MAX = 2.5  # Hz (150 pasos/minuto - caminata rápida)

# === UMBRALES DE ROTACIÓN PARA REPOSO ===
# En reposo, la rotación debe ser mínima
GYRO_RESTING_MAX = 5.0  # velocidad angular máxima para considerar reposo (deg/s)
GYRO_RESTING_VARIANCE_MAX = 10.0  # varianza máxima de rotación

# === ESTRATEGIA DE CLASIFICACIÓN HÍBRIDA ===
# Define cómo combinar información de acelerómetro y giroscopio

# Confianza del acelerómetro (0-1)
ACCEL_CONFIDENCE_HIGH = 0.8  # Si accel está muy seguro, gyro solo valida
ACCEL_CONFIDENCE_LOW = 0.4  # Si accel está inseguro, gyro tiene más peso

# Pesos para decisión híbrida (cuando ambos sensores dan señales mixtas)
WEIGHT_ACCEL = 0.6  # Peso del acelerómetro en decisión final
WEIGHT_GYRO = 0.4  # Peso del giroscopio en decisión final

# === REGLAS DE REFINAMIENTO ===
# Define cómo el giroscopio puede cambiar/validar la clasificación del acelerómetro

# RUMINATING: Solo puede detectarse con giroscopio (patrón de masticación)
GYRO_CAN_DETECT_RUMINATING = True  # Gyro puede cambiar RESTING/OTHER → RUMINATING

# GRAZING: Gyro valida patrón vertical
GYRO_CAN_VALIDATE_GRAZING = True  # Gyro puede cambiar OTHER → GRAZING si hay patrón vertical

# WALKING: Gyro valida ritmo
GYRO_CAN_VALIDATE_WALKING = True  # Gyro puede cambiar OTHER → WALKING si hay ritmo

# RESTING: Gyro puede validar e invalidar
GYRO_CAN_VALIDATE_RESTING = True  # Gyro puede validar o cambiar RESTING
GYRO_CAN_INVALIDATE_RESTING = True  # Gyro puede cambiar RESTING → OTHER si hay rotación

# === FILTRADO Y PREPROCESAMIENTO ===
# Aplicar filtro paso-bajo al giroscopio para eliminar ruido de alta frecuencia
GYRO_APPLY_FILTER = True
GYRO_FILTER_CUTOFF = 3.0  # Hz (frecuencia de corte)
GYRO_FILTER_ORDER = 2  # Orden del filtro Butterworth

# === DETECCIÓN DE PATRONES RÍTMICOS ===
# Parámetros para FFT (Fast Fourier Transform) y análisis de frecuencia
FFT_ENABLE = True  # Activar análisis de frecuencia
FFT_FREQ_RESOLUTION = 0.1  # Hz (resolución de frecuencia)
FFT_PEAK_PROMINENCE = 0.3  # Prominencia mínima para detectar pico (0-1)

# === CALIBRACIÓN DE GIROSCOPIO ===
# El giroscopio también necesita calibración para eliminar drift/bias
GYRO_CALIBRATION_SAMPLES = 500  # Usar primeros N samples para calibrar bias
GYRO_CALIBRATION_METHOD = 'mean'  # 'mean' o 'median' para estimar bias

# === UMBRALES DE MAGNITUD ANGULAR ===
# Magnitud angular = √(gX² + gY² + gZ²)
GYRO_MAGNITUDE_RESTING_MAX = 8.0  # deg/s
GYRO_MAGNITUDE_RUMINATING_MIN = 10.0  # deg/s
GYRO_MAGNITUDE_RUMINATING_MAX = 60.0  # deg/s
GYRO_MAGNITUDE_GRAZING_MIN = 15.0  # deg/s
GYRO_MAGNITUDE_WALKING_MIN = 25.0  # deg/s

# === VALIDACIÓN Y DEPURACIÓN ===
GYRO_DEBUG = False  # Imprimir información de depuración
GYRO_SAVE_FEATURES = True  # Guardar features de gyro en resultados CSV
