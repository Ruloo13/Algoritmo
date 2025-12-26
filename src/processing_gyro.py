"""
Módulo de Procesamiento de Señales con Giroscopio
==================================================

Extiende processing.py agregando funciones para procesar datos del giroscopio.
Reutiliza todas las funciones existentes del acelerómetro.
"""

import numpy as np
from typing import Dict, Tuple
from scipy import signal
from scipy.fft import fft, fftfreq

# Importar todas las funciones del módulo base
from .processing import decompose_accelerations, compute_window_features
from . import config_gyro as config


def calibrate_gyro_bias(gyro_data: np.ndarray, 
                        method: str = 'mean') -> np.ndarray:
    """
    Calibra el bias/drift del giroscopio durante período de reposo.
    
    El giroscopio tiene un offset constante (bias) que debe ser removido.
    Se asume que las primeras muestras corresponden a animal quieto.
    
    Parámetros:
    -----------
    gyro_data : np.ndarray
        Array (N, 3) con lecturas del giroscopio [gyro_x, gyro_y, gyro_z]
    method : str
        Método para estimar bias: 'mean' o 'median'
    
    Retorna:
    --------
    np.ndarray
        Vector (3,) con bias estimado [bias_x, bias_y, bias_z]
    """
    n_samples = min(len(gyro_data), config.GYRO_CALIBRATION_SAMPLES)
    calibration_window = gyro_data[:n_samples]
    
    if method == 'median':
        bias = np.median(calibration_window, axis=0)
    else:  # 'mean'
        bias = np.mean(calibration_window, axis=0)
    
    return bias


def remove_gyro_bias(gyro_data: np.ndarray, bias: np.ndarray) -> np.ndarray:
    """
    Remueve el bias calibrado del giroscopio.
    
    Parámetros:
    -----------
    gyro_data : np.ndarray
        Array (N, 3) con lecturas del giroscopio
    bias : np.ndarray
        Vector (3,) con bias a remover
    
    Retorna:
    --------
    np.ndarray
        Array (N, 3) con giroscopio calibrado
    """
    return gyro_data - bias


def apply_gyro_filter(gyro_data: np.ndarray, 
                      sample_rate: int = None,
                      cutoff: float = None) -> np.ndarray:
    """
    Aplica filtro paso-bajo Butterworth al giroscopio para eliminar ruido.
    
    Parámetros:
    -----------
    gyro_data : np.ndarray
        Array (N, 3) con datos del giroscopio
    sample_rate : int
        Frecuencia de muestreo en Hz (None = usar config)
    cutoff : float
        Frecuencia de corte en Hz (None = usar config)
    
    Retorna:
    --------
    np.ndarray
        Array (N, 3) con giroscopio filtrado
    """
    if sample_rate is None:
        sample_rate = config.GYRO_SAMPLE_RATE
    if cutoff is None:
        cutoff = config.GYRO_FILTER_CUTOFF
    
    # Diseñar filtro Butterworth
    nyquist = sample_rate / 2
    normalized_cutoff = cutoff / nyquist
    b, a = signal.butter(config.GYRO_FILTER_ORDER, normalized_cutoff, btype='low')
    
    # Aplicar filtro a cada eje
    gyro_filtered = np.zeros_like(gyro_data)
    for i in range(3):
        gyro_filtered[:, i] = signal.filtfilt(b, a, gyro_data[:, i])
    
    return gyro_filtered


def compute_gyro_magnitude(gyro_window: np.ndarray) -> np.ndarray:
    """
    Calcula la magnitud angular total del giroscopio.
    
    Magnitud = √(gX² + gY² + gZ²)
    Representa la velocidad angular total independiente de la dirección.
    
    Parámetros:
    -----------
    gyro_window : np.ndarray
        Array (N, 3) con datos del giroscopio [gyro_x, gyro_y, gyro_z]
    
    Retorna:
    --------
    np.ndarray
        Array (N,) con magnitudes angulares en deg/s
    """
    return np.linalg.norm(gyro_window, axis=1)


def compute_gyro_variance(gyro_window: np.ndarray) -> Dict[str, float]:
    """
    Calcula varianzas del giroscopio por eje y total.
    
    La varianza indica cuánto varía la rotación en el tiempo.
    - Varianza baja: rotación constante o nula (reposo)
    - Varianza alta: rotación variable (movimiento dinámico)
    
    Parámetros:
    -----------
    gyro_window : np.ndarray
        Array (N, 3) con datos del giroscopio
    
    Retorna:
    --------
    Dict[str, float]
        - 'var_x': Varianza en eje X
        - 'var_y': Varianza en eje Y
        - 'var_z': Varianza en eje Z
        - 'var_total': Varianza de la magnitud angular
    """
    magnitude = compute_gyro_magnitude(gyro_window)
    
    return {
        'var_x': np.var(gyro_window[:, 0]),
        'var_y': np.var(gyro_window[:, 1]),
        'var_z': np.var(gyro_window[:, 2]),
        'var_total': np.var(magnitude)
    }


def detect_rotation_pattern(gyro_window: np.ndarray,
                           sample_rate: int = None) -> Dict[str, float]:
    """
    Detecta patrones rítmicos en la rotación usando FFT.
    
    Analiza las frecuencias dominantes en la señal de rotación.
    Útil para identificar:
    - Masticación (RUMINATING): ~0.5-2 Hz
    - Pasos (WALKING): ~0.3-2.5 Hz
    - Movimientos de cabeza (GRAZING): Irregular
    
    Parámetros:
    -----------
    gyro_window : np.ndarray
        Array (N, 3) con datos del giroscopio
    sample_rate : int
        Frecuencia de muestreo en Hz (None = usar config)
    
    Retorna:
    --------
    Dict[str, float]
        - 'peak_freq': Frecuencia dominante (Hz)
        - 'peak_power': Potencia del pico dominante
        - 'has_rhythm': Bool indicando si hay patrón rítmico
        - 'rhythm_strength': Fuerza del ritmo (0-1)
    """
    if sample_rate is None:
        sample_rate = config.GYRO_SAMPLE_RATE
    
    # Calcular magnitud angular
    magnitude = compute_gyro_magnitude(gyro_window)
    N = len(magnitude)
    
    # Aplicar FFT
    fft_values = fft(magnitude)
    fft_freqs = fftfreq(N, 1/sample_rate)
    
    # Tomar solo frecuencias positivas
    positive_freqs = fft_freqs[:N//2]
    power_spectrum = np.abs(fft_values[:N//2]) ** 2
    
    # Normalizar espectro
    if np.max(power_spectrum) > 0:
        power_spectrum_norm = power_spectrum / np.max(power_spectrum)
    else:
        power_spectrum_norm = power_spectrum
    
    # Buscar pico dominante (ignorar DC component en freq=0)
    valid_freqs = positive_freqs > 0.1  # Ignorar frecuencias muy bajas
    if np.any(valid_freqs):
        valid_power = power_spectrum_norm[valid_freqs]
        valid_freq_values = positive_freqs[valid_freqs]
        
        peak_idx = np.argmax(valid_power)
        peak_freq = valid_freq_values[peak_idx]
        peak_power = valid_power[peak_idx]
    else:
        peak_freq = 0.0
        peak_power = 0.0
    
    # Determinar si hay ritmo
    has_rhythm = peak_power > config.FFT_PEAK_PROMINENCE
    rhythm_strength = min(peak_power, 1.0)
    
    return {
        'peak_freq': peak_freq,
        'peak_power': peak_power,
        'has_rhythm': has_rhythm,
        'rhythm_strength': rhythm_strength
    }


def compute_gyro_decomposition(gyro_window: np.ndarray,
                               gravity_ref: np.ndarray) -> Dict[str, np.ndarray]:
    """
    Descompone rotación en componentes vertical y horizontal.
    
    Similar a decompose_accelerations pero para giroscopio.
    - Rotación vertical: rotación alrededor de ejes perpendiculares a gravedad (cabeza arriba/abajo)
    - Rotación horizontal: rotación alrededor del eje de gravedad (giro lateral)
    
    Parámetros:
    -----------
    gyro_window : np.ndarray
        Array (N, 3) con datos del giroscopio [gyro_x, gyro_y, gyro_z]
    gravity_ref : np.ndarray
        Vector unitario (3,) que define dirección de gravedad
    
    Retorna:
    --------
    Dict[str, np.ndarray]
        - 'rotation_vertical': Magnitud de rotación vertical (deg/s)
        - 'rotation_horizontal': Rotación alrededor del eje vertical (deg/s)
        - 'rotation_total': Magnitud total de rotación (deg/s)
    """
    N = len(gyro_window)
    
    # Componente de rotación alrededor del eje de gravedad (horizontal)
    rotation_horizontal = np.dot(gyro_window, gravity_ref)
    
    # Magnitud total
    rotation_total = compute_gyro_magnitude(gyro_window)
    
    # Componente de rotación perpendicular a gravedad (vertical)
    rotation_vertical = np.sqrt(
        np.maximum(rotation_total**2 - rotation_horizontal**2, 0)
    )
    
    return {
        'rotation_vertical': rotation_vertical,
        'rotation_horizontal': rotation_horizontal,
        'rotation_total': rotation_total
    }


def compute_window_features_with_gyro(accel_window: np.ndarray,
                                     gyro_window: np.ndarray,
                                     gravity_ref: np.ndarray,
                                     g_magnitude: float,
                                     gyro_bias: np.ndarray = None,
                                     intensity_params: Dict = None) -> Dict[str, float]:
    """
    Calcula features combinados de acelerómetro + giroscopio para una ventana.
    
    Esta función:
    1. Descompone aceleraciones en componentes vertical/horizontal
    2. Calcula todos los features del acelerómetro (reutiliza código base)
    3. Procesa datos del giroscopio
    4. Agrega features específicos de rotación
    
    Parámetros:
    -----------
    accel_window : np.ndarray
        Array (N, 3) con aceleraciones [accel_x, accel_y, accel_z]
    gyro_window : np.ndarray
        Array (N, 3) con giroscopio [gyro_x, gyro_y, gyro_z]
    gravity_ref : np.ndarray
        Vector unitario (3,) de dirección de gravedad
    g_magnitude : float
        Magnitud de gravedad
    gyro_bias : np.ndarray
        Bias del giroscopio (None = sin calibrar)
    intensity_params : Dict
        Parámetros de calibración dinámica (None = sin calibrar)
    
    Retorna:
    --------
    Dict[str, float]
        Diccionario con todos los features de acelerómetro + gyro
    """
    # 1. Descomponer aceleraciones y calcular features del acelerómetro
    components = decompose_accelerations(accel_window, gravity_ref, g_magnitude)
    features = compute_window_features(components, intensity_params)
    
    # 2. Preprocesar giroscopio
    if gyro_bias is not None:
        gyro_window = remove_gyro_bias(gyro_window, gyro_bias)
    
    if config.GYRO_APPLY_FILTER:
        gyro_window = apply_gyro_filter(gyro_window)
    
    # 3. Features básicos de giroscopio
    gyro_magnitude = compute_gyro_magnitude(gyro_window)
    gyro_variance = compute_gyro_variance(gyro_window)
    
    features['gyro_mean'] = np.mean(gyro_magnitude)
    features['gyro_std'] = np.std(gyro_magnitude)
    features['gyro_var_x'] = gyro_variance['var_x']
    features['gyro_var_y'] = gyro_variance['var_y']
    features['gyro_var_z'] = gyro_variance['var_z']
    features['gyro_var_total'] = gyro_variance['var_total']
    
    # 4. Descomposición de rotación
    gyro_decomp = compute_gyro_decomposition(gyro_window, gravity_ref)
    features['gyro_rotation_vertical_mean'] = np.mean(gyro_decomp['rotation_vertical'])
    features['gyro_rotation_horizontal_mean'] = np.mean(np.abs(gyro_decomp['rotation_horizontal']))
    features['gyro_rotation_total_mean'] = np.mean(gyro_decomp['rotation_total'])
    
    features['gyro_rotation_vertical_var'] = np.var(gyro_decomp['rotation_vertical'])
    features['gyro_rotation_horizontal_var'] = np.var(gyro_decomp['rotation_horizontal'])
    
    # Ratio rotación vertical/horizontal
    horizontal_mean = features['gyro_rotation_horizontal_mean']
    if horizontal_mean > config.EPSILON:
        features['gyro_rotation_ratio'] = features['gyro_rotation_vertical_mean'] / horizontal_mean
    else:
        features['gyro_rotation_ratio'] = 0.0
    
    # 5. Detección de patrones rítmicos (FFT)
    if config.FFT_ENABLE:
        pattern = detect_rotation_pattern(gyro_window)
        features['gyro_peak_freq'] = pattern['peak_freq']
        features['gyro_peak_power'] = pattern['peak_power']
        features['gyro_has_rhythm'] = pattern['has_rhythm']
        features['gyro_rhythm_strength'] = pattern['rhythm_strength']
    
    return features
