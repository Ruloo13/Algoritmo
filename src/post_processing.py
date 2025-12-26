"""
Módulo de Post-Procesamiento
============================

Aplica suavizado temporal y correcciones lógicas sobre clasificaciones.
Útil para eliminar transiciones rápidas e ilógicas.
"""

import numpy as np
from typing import List
from . import config


def apply_temporal_smoothing(behaviors: List[str], 
                             window_size: int = 5,
                             mode: str = 'majority') -> List[str]:
    """
    Suaviza clasificaciones usando ventana deslizante.
    
    Elimina transiciones rápidas (ej: RESTING-GRAZING-RESTING en 45 seg).
    
    Parámetros:
    -----------
    behaviors : List[str]
        Secuencia de comportamientos clasificados
    window_size : int
        Tamaño de ventana para suavizado (número de clasificaciones)
    mode : str
        'majority': Voto mayoritario
        'median': Mediana de comportamientos ordenados
    
    Retorna:
    --------
    List[str]
        Comportamientos suavizados
    """
    if len(behaviors) < window_size:
        return behaviors
    
    smoothed = behaviors.copy()
    half_window = window_size // 2
    
    for i in range(half_window, len(behaviors) - half_window):
        window = behaviors[i - half_window:i + half_window + 1]
        
        if mode == 'majority':
            # Voto mayoritario
            counts = {}
            for b in window:
                counts[b] = counts.get(b, 0) + 1
            smoothed[i] = max(counts, key=counts.get)
    
    return smoothed


def detect_rest_periods(behaviors: List[str],
                        accel_vars: np.ndarray,
                        gyro_means: np.ndarray,
                        min_duration: int = 10,
                        accel_threshold: float = 50.0,
                        gyro_threshold: float = 2.0) -> List[str]:
    """
    Detecta períodos largos de descanso basándose en baja actividad prolongada.
    
    Estrategia:
    - Si hay N ventanas consecutivas con baja varianza accel y bajo gyro → RESTING
    - Sobrescribe clasificaciones previas si hay evidencia fuerte
    
    Parámetros:
    -----------
    behaviors : List[str]
        Clasificaciones originales
    accel_vars : np.ndarray
        Varianza total del acelerómetro por ventana
    gyro_means : np.ndarray
        Rotación media del giroscopio por ventana
    min_duration : int
        Número mínimo de ventanas consecutivas para considerar descanso
    accel_threshold : float
        Varianza máxima de acelerómetro para RESTING
    gyro_threshold : float
        Rotación máxima del giroscopio para RESTING (deg/s)
    
    Retorna:
    --------
    List[str]
        Comportamientos corregidos
    """
    corrected = behaviors.copy()
    n = len(behaviors)
    
    # Identificar ventanas candidatas a RESTING
    is_quiet = (accel_vars < accel_threshold) & (gyro_means < gyro_threshold)
    
    # Buscar secuencias largas de quietud
    i = 0
    while i < n:
        if is_quiet[i]:
            # Contar cuántas ventanas consecutivas cumplen criterio
            j = i
            while j < n and is_quiet[j]:
                j += 1
            
            # Si la secuencia es larga, marcar como RESTING
            duration = j - i
            if duration >= min_duration:
                for k in range(i, j):
                    # Solo sobrescribir si no es RUMINATING (tiene prioridad)
                    if corrected[k] != config.BEHAVIOR_RUMINATING:
                        corrected[k] = config.BEHAVIOR_RESTING
            
            i = j
        else:
            i += 1
    
    return corrected


def fix_isolated_behaviors(behaviors: List[str],
                           min_duration: int = 3) -> List[str]:
    """
    Elimina comportamientos aislados (duración < min_duration).
    
    Ejemplo: GRAZING-GRAZING-WALKING-GRAZING-GRAZING → todo GRAZING
    
    Parámetros:
    -----------
    behaviors : List[str]
        Clasificaciones originales
    min_duration : int
        Duración mínima (en ventanas) para mantener comportamiento
    
    Retorna:
    --------
    List[str]
        Comportamientos corregidos
    """
    corrected = behaviors.copy()
    n = len(behaviors)
    
    i = 0
    while i < n:
        current = behaviors[i]
        
        # Contar duración del comportamiento actual
        j = i
        while j < n and behaviors[j] == current:
            j += 1
        
        duration = j - i
        
        # Si es muy corto, reemplazar con comportamiento vecino
        if duration < min_duration and i > 0:
            prev_behavior = corrected[i - 1]
            for k in range(i, j):
                corrected[k] = prev_behavior
        
        i = j
    
    return corrected


def apply_biological_rules(behaviors: List[str],
                          timestamps: np.ndarray = None) -> List[str]:
    """
    Aplica reglas biológicas sobre clasificaciones.
    
    Ejemplos:
    - RESTING → WALKING directo es improbable (animal se levanta gradualmente)
    - Durante noche (22:00-06:00) favorece RESTING sobre GRAZING
    
    Parámetros:
    -----------
    behaviors : List[str]
        Clasificaciones originales
    timestamps : np.ndarray, opcional
        Timestamps de cada ventana (para detectar hora del día)
    
    Retorna:
    --------
    List[str]
        Comportamientos corregidos
    """
    corrected = behaviors.copy()
    
    # TODO: Implementar reglas específicas según necesidad
    # Por ahora, retornar sin cambios
    
    return corrected


def post_process_pipeline(behaviors: List[str],
                         features_df = None,
                         enable_smoothing: bool = True,
                         enable_rest_detection: bool = True,
                         enable_isolated_fix: bool = False) -> List[str]:  # DESACTIVADO por defecto
    """
    Pipeline completo de post-procesamiento.
    
    Aplica múltiples correcciones en secuencia:
    1. Detectar períodos largos de descanso
    2. Eliminar comportamientos aislados (DESACTIVADO - empeora resultados)
    3. Suavizado temporal (LIMITADO - solo para transiciones rápidas)
    
    Parámetros:
    -----------
    behaviors : List[str]
        Clasificaciones originales
    features_df : pd.DataFrame, opcional
        DataFrame con features (var_total, gyro_mean, etc.)
    enable_smoothing : bool
        Activar suavizado temporal
    enable_rest_detection : bool
        Activar detección de períodos de descanso
    enable_isolated_fix : bool
        Activar eliminación de comportamientos aislados
    
    Retorna:
    --------
    List[str]
        Comportamientos post-procesados
    """
    result = behaviors.copy()
    
    # Paso 1: Detectar períodos largos de descanso
    if enable_rest_detection and features_df is not None:
        if 'var_total' in features_df.columns and 'gyro_mean' in features_df.columns:
            result = detect_rest_periods(
                result,
                features_df['var_total'].values,
                features_df['gyro_mean'].values,
                min_duration=15,  # 15 ventanas × 15 seg = 3.75 minutos (más estricto)
                accel_threshold=30.0,  # Más estricto (antes 50.0)
                gyro_threshold=1.5  # Más estricto (antes 2.0)
            )
    
    # Paso 2: Eliminar comportamientos aislados (DESACTIVADO - convierte todo a GRAZING)
    # if enable_isolated_fix:
    #     result = fix_isolated_behaviors(result, min_duration=3)
    
    # Paso 3: Suavizado temporal MUY LIMITADO (solo ventana de 3)
    # if enable_smoothing:
    #     result = apply_temporal_smoothing(result, window_size=3, mode='majority')
    
    return result
