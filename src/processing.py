"""
Módulo de Procesamiento de Señales
===================================

Funciones para descomponer aceleraciones y calcular features por ventana.
"""

import numpy as np
from typing import Dict
from . import config


def decompose_accelerations(accel_window: np.ndarray, 
                           gravity_ref: np.ndarray, 
                           g_magnitude: float) -> Dict[str, np.ndarray]:
    """
    Descompone aceleraciones en componentes vertical y horizontal
    respecto al vector de gravedad calibrado.
    
    Esta función separa el movimiento dinámico del animal en:
    - Componente vertical: movimiento en dirección de gravedad (arriba/abajo)
    - Componente horizontal: movimiento perpendicular a gravedad
    - Magnitud total: magnitud del vector de aceleración dinámica
    
    Parámetros:
    -----------
    accel_window : np.ndarray
        Array (N, 3) con lecturas crudas del acelerómetro
        Columnas: [accel_x, accel_y, accel_z]
    gravity_ref : np.ndarray
        Vector unitario (3,) que define "abajo" (de calibrate_orientation)
    g_magnitude : float
        Magnitud de gravedad en las mismas unidades que accel_window
    
    Retorna:
    --------
    Dict[str, np.ndarray]
        - 'vertical': Array (N,) con componente vertical
            > 0: movimiento hacia arriba (ej: levantar cabeza)
            < 0: movimiento hacia abajo (ej: bajar cabeza)
        - 'horizontal': Array (N,) con magnitud de componente horizontal
            Siempre ≥ 0 (no sabemos dirección, solo magnitud)
        - 'total': Array (N,) con magnitud total de aceleración dinámica
            Siempre ≥ 0
    
    Interpretación Física:
    ----------------------
    - VERTICAL ALTO: Animal mueve cabeza/cuerpo arriba-abajo (pastoreo, comer)
    - HORIZONTAL ALTO: Animal se desplaza lateralmente (caminar, trotar)
    - TOTAL BAJO: Animal quieto (descanso, rumia)
    
    Ejemplo:
    --------
    >>> window = np.random.rand(256, 3) * 2 + [0, 0, 9.8]
    >>> gravity = np.array([0, 0, 1])
    >>> components = decompose_accelerations(window, gravity, 9.8)
    >>> print(f"Movimiento vertical promedio: {np.mean(components['vertical']):.3f}")
    >>> print(f"Movimiento horizontal promedio: {np.mean(components['horizontal']):.3f}")
    """
    N = len(accel_window)
    
    # 1. Remover componente estática de gravedad
    # La gravedad es una aceleración constante que siempre está presente
    # gravity_vector_full es el vector de gravedad en las unidades originales
    gravity_vector_full = gravity_ref * g_magnitude  # ej: [0, 0, 9.8] si gravedad en +Z
    
    # Restar gravedad de cada muestra para obtener solo aceleraciones dinámicas
    accel_dynamic = accel_window - gravity_vector_full
    # Ahora accel_dynamic solo contiene movimiento, no la gravedad estática
    
    # 2. Componente vertical (proyección sobre el eje de gravedad)
    # Usamos producto punto para proyectar cada vector dinámico sobre gravity_ref
    # vertical[i] = dot(accel_dynamic[i], gravity_ref)
    vertical_component = np.dot(accel_dynamic, gravity_ref)
    # Resultado: array (N,) con valores positivos/negativos
    #   Positivo: aceleración hacia arriba (contra gravedad)
    #   Negativo: aceleración hacia abajo (con gravedad)
    
    # 3. Magnitud total de aceleración dinámica
    # Calculamos la norma L2 de cada vector dinámico
    total_magnitude = np.linalg.norm(accel_dynamic, axis=1)
    # Resultado: array (N,) con magnitudes siempre ≥ 0
    
    # 4. Componente horizontal (perpendicular a gravedad)
    # Por el teorema de Pitágoras en 3D:
    #   total² = vertical² + horizontal²
    # Por lo tanto:
    #   horizontal = sqrt(total² - vertical²)
    horizontal_component = np.sqrt(
        np.maximum(total_magnitude**2 - vertical_component**2, 0)
    )
    # El np.maximum evita valores negativos por errores de redondeo numérico
    # Resultado: array (N,) con magnitudes siempre ≥ 0
    
    return {
        'vertical': vertical_component,      # Array (N,) - puede ser +/-
        'horizontal': horizontal_component,  # Array (N,) - siempre ≥ 0
        'total': total_magnitude            # Array (N,) - siempre ≥ 0
    }


def compute_window_features(components: Dict[str, np.ndarray], 
                           intensity_params: Dict[str, float] = None) -> Dict[str, float]:
    """
    Calcula features estadísticas de una ventana de ~5 segundos.
    
    Extrae características relevantes para clasificación de comportamiento:
    - Varianzas: indican nivel de actividad
    - Medias: indican intensidad promedio
    - Desviaciones estándar: complementan varianzas
    - Máximos: detectan picos de actividad
    - Ratios: indican tipo de movimiento (vertical vs horizontal)
    
    Si se proporcionan parámetros de calibración dinámica, también calcula
    features normalizadas relativas a los comportamientos de referencia.
    
    Parámetros:
    -----------
    components : Dict[str, np.ndarray]
        Diccionario retornado por decompose_accelerations con:
        - 'vertical': Array (N,)
        - 'horizontal': Array (N,)
        - 'total': Array (N,)
    intensity_params : Dict[str, float], opcional
        Parámetros de calibrate_intensity. Si se proporciona,
        agrega features normalizadas.
    
    Retorna:
    --------
    Dict[str, float]
        Diccionario con todas las features:
        
        Features básicas (siempre presentes):
        - var_vertical, var_horizontal, var_total: Varianzas
        - mean_vertical, mean_horizontal, mean_total: Medias
        - std_vertical, std_horizontal, std_total: Desv. estándar
        - max_total, max_vertical: Valores máximos
        - ratio_vert_horiz: Ratio varianza vertical / horizontal
        
        Features normalizadas (solo si intensity_params != None):
        - var_total_normalized: Varianza normalizada por baseline
        - var_vertical_normalized: Varianza vertical normalizada
        - var_horizontal_normalized: Varianza horizontal normalizada
        - ratio_vs_grazing: Ratio respecto a pastoreo típico
        - ratio_vs_walking: Ratio respecto a caminata típica
    
    Ejemplo:
    --------
    >>> components = decompose_accelerations(window, gravity_ref, g_mag)
    >>> features = compute_window_features(components)
    >>> print(f"Varianza total: {features['var_total']:.4f}")
    >>> print(f"Ratio vert/horiz: {features['ratio_vert_horiz']:.2f}")
    """
    
    # Features básicas (valores absolutos)
    features = {
        # === VARIANZAS ===
        # Miden dispersión del movimiento (actividad)
        'var_vertical': np.var(components['vertical']),
        'var_horizontal': np.var(components['horizontal']),
        'var_total': np.var(components['total']),
        
        # === MEDIAS ===
        # Miden intensidad promedio
        'mean_vertical': np.mean(components['vertical']),
        'mean_horizontal': np.mean(components['horizontal']),
        'mean_total': np.mean(components['total']),
        
        # === DESVIACIONES ESTÁNDAR ===
        # Raíz de la varianza, misma info en escala lineal
        'std_vertical': np.std(components['vertical']),
        'std_horizontal': np.std(components['horizontal']),
        'std_total': np.std(components['total']),
        
        # === VALORES EXTREMOS ===
        # Detectan picos de actividad
        'max_total': np.max(components['total']),
        'max_vertical': np.max(np.abs(components['vertical'])),
        
        # === RATIO DE COMPONENTES ===
        # Indica tipo de movimiento predominante
        # > 1: predomina movimiento vertical (pastoreo, comer)
        # < 1: predomina movimiento horizontal (caminar)
        'ratio_vert_horiz': np.var(components['vertical']) / 
                           (np.var(components['horizontal']) + config.EPSILON)
    }
    
    # Si hay calibración dinámica, agregar features normalizadas
    if intensity_params is not None:
        baseline = intensity_params['baseline_var']
        
        # === VARIANZAS NORMALIZADAS ===
        # Normaliza por varianza baseline (reposo)
        # Valores típicos:
        #   ~1.0: similar a reposo
        #   2-3: actividad moderada
        #   >5: actividad alta
        features['var_total_normalized'] = features['var_total'] / (baseline + config.EPSILON)
        features['var_vertical_normalized'] = features['var_vertical'] / (baseline + config.EPSILON)
        features['var_horizontal_normalized'] = features['var_horizontal'] / (baseline + config.EPSILON)
        
        # === RATIOS VS COMPORTAMIENTOS CONOCIDOS ===
        # Compara con referencias de calibración
        
        # Ratio vs pastoreo: ~1.0 indica comportamiento similar a pastoreo
        features['ratio_vs_grazing'] = features['var_total'] / \
                                       (intensity_params['grazing_var'] + config.EPSILON)
        
        # Ratio vs caminata: ~1.0 indica comportamiento similar a caminata
        features['ratio_vs_walking'] = features['var_total'] / \
                                       (intensity_params['walking_var'] + config.EPSILON)
    
    return features


def calculate_energy_features(components: Dict[str, np.ndarray]) -> Dict[str, float]:
    """
    Calcula features adicionales de energía de la señal.
    
    Útil para análisis más avanzados o ajuste fino del clasificador.
    
    Parámetros:
    -----------
    components : Dict[str, np.ndarray]
        Componentes de decompose_accelerations
    
    Retorna:
    --------
    Dict[str, float]
        Features de energía:
        - energy_vertical: Energía de componente vertical
        - energy_horizontal: Energía de componente horizontal
        - energy_total: Energía total
        - rms_vertical: Root Mean Square vertical
        - rms_horizontal: Root Mean Square horizontal
        - rms_total: Root Mean Square total
    """
    features = {
        # Energía = suma de cuadrados
        'energy_vertical': np.sum(components['vertical']**2),
        'energy_horizontal': np.sum(components['horizontal']**2),
        'energy_total': np.sum(components['total']**2),
        
        # RMS = raíz del promedio de cuadrados
        'rms_vertical': np.sqrt(np.mean(components['vertical']**2)),
        'rms_horizontal': np.sqrt(np.mean(components['horizontal']**2)),
        'rms_total': np.sqrt(np.mean(components['total']**2))
    }
    
    return features


def calculate_frequency_features(components: Dict[str, np.ndarray], 
                                sample_rate: int = None) -> Dict[str, float]:
    """
    Calcula features en el dominio de frecuencia usando FFT.
    
    Útil para detectar movimientos periódicos como masticación o pasos.
    
    Parámetros:
    -----------
    components : Dict[str, np.ndarray]
        Componentes de decompose_accelerations
    sample_rate : int, opcional
        Frecuencia de muestreo en Hz. Por defecto usa config.SAMPLE_RATE
    
    Retorna:
    --------
    Dict[str, float]
        Features de frecuencia:
        - dominant_freq_vertical: Frecuencia dominante en componente vertical
        - dominant_freq_horizontal: Frecuencia dominante en componente horizontal
        - spectral_energy_low: Energía en banda baja (0-1 Hz)
        - spectral_energy_mid: Energía en banda media (1-5 Hz)
        - spectral_energy_high: Energía en banda alta (5-25 Hz)
    """
    if sample_rate is None:
        sample_rate = config.SAMPLE_RATE
    
    # FFT de componente vertical
    fft_vert = np.fft.rfft(components['vertical'])
    freqs_vert = np.fft.rfftfreq(len(components['vertical']), 1/sample_rate)
    power_vert = np.abs(fft_vert)**2
    
    # FFT de componente horizontal
    fft_horiz = np.fft.rfft(components['horizontal'])
    power_horiz = np.abs(fft_horiz)**2
    
    # Frecuencias dominantes (excluir DC component en índice 0)
    dominant_freq_vert = freqs_vert[1 + np.argmax(power_vert[1:])]
    dominant_freq_horiz = freqs_vert[1 + np.argmax(power_horiz[1:])]
    
    # Energía en bandas
    low_band = (freqs_vert >= 0) & (freqs_vert < 1)
    mid_band = (freqs_vert >= 1) & (freqs_vert < 5)
    high_band = (freqs_vert >= 5) & (freqs_vert < 25)
    
    features = {
        'dominant_freq_vertical': dominant_freq_vert,
        'dominant_freq_horizontal': dominant_freq_horiz,
        'spectral_energy_low': np.sum(power_vert[low_band]),
        'spectral_energy_mid': np.sum(power_vert[mid_band]),
        'spectral_energy_high': np.sum(power_vert[high_band])
    }
    
    return features
