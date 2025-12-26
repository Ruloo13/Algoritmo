"""
Configuración del Algoritmo de Clasificación de Comportamiento Animal
====================================================================

Este archivo contiene todos los parámetros configurables del algoritmo.
Modificar estos valores para ajustar el comportamiento del clasificador.
"""

# === PARÁMETROS DE MUESTREO ===
SAMPLE_RATE = 10  # Hz - Frecuencia de muestreo del acelerómetro (ajustado para datalogger real)
WINDOW_SIZE = 150  # muestras (~15 segundos a 10Hz) - óptimo para reducir OTHER y capturar comportamientos completos
WINDOW_OVERLAP = 0  # muestras (0 = sin solapamiento entre ventanas)

# === PARÁMETROS DE CALIBRACIÓN ===
# Fase 1: Calibración de orientación estática
CALIBRATION_ORIENTATION_SAMPLES = 500  # primeros 10 segundos
STILLNESS_THRESHOLD = 100.0  # varianza máxima para considerar "animal quieto" (en miliG²)

# Fase 2: Calibración dinámica de intensidad
CALIBRATION_INTENSITY_DURATION = 7200  # segundos (2 horas)
CALIBRATION_INTENSITY_SAMPLES = CALIBRATION_INTENSITY_DURATION * SAMPLE_RATE  # 360000 muestras

# Recalibración adaptativa
ENABLE_ADAPTIVE_RECALIBRATION = True  # Activar recalibración automática
RECALIBRATION_INTERVAL_HOURS = 12.0  # Recalibrar cada 12 horas
RECALIBRATION_DRIFT_THRESHOLD = 15.0  # Desviación mínima en grados para recalibrar
RECALIBRATION_MIN_STILLNESS = 80.0  # Umbral de quietud para ventanas de recalibración

# === UMBRALES ABSOLUTOS (Estrategia A - sin calibración dinámica) ===
# Usados por classify_absolute()
# NOTA: Valores ajustados para datos en miliG (1000 miliG = 1g)

# DESCANSO/REPOSO
THRESHOLD_RESTING_VAR = 5000.0  # varianza total máxima (miliG²)
THRESHOLD_RESTING_MEAN = 150.0  # magnitud promedio máxima (miliG)

# RUMIA
THRESHOLD_RUMINATING_VAR_MIN = 3000.0  # varianza total mínima (miliG²)
THRESHOLD_RUMINATING_VAR_MAX = 15000.0  # varianza total máxima (miliG²)
THRESHOLD_RUMINATING_RATIO = 1.0  # ratio vertical/horizontal mínimo

# PASTOREO
THRESHOLD_GRAZING_VAR_VERT = 30000.0  # varianza vertical mínima (miliG²)
THRESHOLD_GRAZING_RATIO = 1.2  # ratio vertical/horizontal mínimo
THRESHOLD_GRAZING_MEAN_MIN = 200.0  # magnitud promedio mínima (miliG)
THRESHOLD_GRAZING_MEAN_MAX = 700.0  # magnitud promedio máxima (miliG)

# CAMINATA
THRESHOLD_WALKING_VAR = 50000.0  # varianza total mínima (miliG²)

# === UMBRALES RELATIVOS (Estrategia B - CON calibración dinámica - RECOMENDADO) ===
# Usados por classify_relative()
# Estos son multiplicadores respecto a los valores de calibración

# DESCANSO
RELATIVE_RESTING_FACTOR = 4.0  # varianza < 4.0× baseline (ajustado por validación - mejorar recall)

# RUMIA
RELATIVE_RUMINATING_MIN = 2.0  # varianza > 2.0× baseline (era 1.5)
RELATIVE_RUMINATING_MAX = 5.0  # varianza < 5.0× baseline (era 3.0, más rango)
RELATIVE_RUMINATING_RATIO = 0.8  # ratio vertical/horizontal mínimo (era 1.0, menos estricto)

# PASTOREO
RELATIVE_GRAZING_MIN = 0.5  # ratio vs grazing > 0.5 (era 0.7, más permisivo)
RELATIVE_GRAZING_MAX = 2.5  # ratio vs grazing < 2.5 (aumentado para capturar más pastoreo - validación)
RELATIVE_GRAZING_RATIO = 0.4  # ratio vertical/horizontal mínimo (menos estricto para captar más ventanas)

# CAMINATA
RELATIVE_WALKING_FACTOR = 0.6  # ratio vs walking > 0.6 (restrictivo para evitar sobre-clasificación - validación)
RELATIVE_WALKING_RATIO = 1.2  # ratio vertical/horizontal máximo (busca horizontal dominante)

# === POST-PROCESAMIENTO ===
MIN_BEHAVIOR_DURATION = 2  # ventanas (mínimo ~10 segundos por comportamiento)
MEDIAN_FILTER_SIZE = 3  # ventanas (suavizado temporal de clasificaciones)

# === NOMBRES DE COLUMNAS CSV ===
# Ajustar según el formato de tu archivo CSV
CSV_COLUMN_TIMESTAMP = 'timestamp'
CSV_COLUMN_ACCEL_X = 'accel_x'
CSV_COLUMN_ACCEL_Y = 'accel_y'
CSV_COLUMN_ACCEL_Z = 'accel_z'

# === CATEGORÍAS DE COMPORTAMIENTO ===
BEHAVIOR_RESTING = 'RESTING'
BEHAVIOR_RUMINATING = 'RUMINATING'
BEHAVIOR_GRAZING = 'GRAZING'
BEHAVIOR_WALKING = 'WALKING'
BEHAVIOR_OTHER = 'OTHER'

# Lista de todos los comportamientos
ALL_BEHAVIORS = [
    BEHAVIOR_RESTING,
    BEHAVIOR_RUMINATING,
    BEHAVIOR_GRAZING,
    BEHAVIOR_WALKING,
    BEHAVIOR_OTHER
]

# === CONFIGURACIÓN DE SALIDA ===
SAVE_RESULTS = True  # Guardar resultados en CSV
SAVE_CALIBRATION = True  # Guardar parámetros de calibración
RESULTS_DIR = 'results'
PROCESSED_DATA_DIR = 'data/processed'

# === EPSILON PARA EVITAR DIVISIONES POR CERO ===
EPSILON = 1e-6
