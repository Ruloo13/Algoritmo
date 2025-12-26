"""
Módulo de Orientación Avanzada con Giroscopio
==============================================

Extiende la calibración para calcular roll, pitch, yaw usando giroscopio.
"""

import numpy as np
from typing import Dict, Tuple


def estimate_orientation_from_accel(accel: np.ndarray, gravity_magnitude: float = 9.81) -> Tuple[float, float]:
    """
    Estima roll y pitch solo desde acelerómetro (asume animal quieto).
    
    Parámetros:
    -----------
    accel : np.ndarray
        Vector de aceleración [ax, ay, az]
    gravity_magnitude : float
        Magnitud de gravedad esperada
    
    Retorna:
    --------
    Tuple[float, float]
        (roll, pitch) en radianes
        roll: rotación en eje X (inclinación lateral)
        pitch: rotación en eje Y (inclinación adelante/atrás)
    
    Fórmulas:
    ---------
    roll  = atan2(ay, az)
    pitch = atan2(-ax, sqrt(ay² + az²))
    """
    ax, ay, az = accel
    
    # Roll: ángulo de rotación sobre eje X
    # Positivo = inclinado a la derecha
    roll = np.arctan2(ay, az)
    
    # Pitch: ángulo de rotación sobre eje Y
    # Positivo = inclinado hacia adelante
    pitch = np.arctan2(-ax, np.sqrt(ay**2 + az**2))
    
    return roll, pitch


def calibrate_orientation_with_gyro(accel_data: np.ndarray, 
                                    gyro_data: np.ndarray,
                                    sample_rate: float = 50.0) -> Dict[str, any]:
    """
    Calibración avanzada que determina sistema de coordenadas completo.
    
    Usa acelerómetro para gravedad y giroscopio para refinar orientación.
    
    Parámetros:
    -----------
    accel_data : np.ndarray
        Array (N, 3) con [ax, ay, az] de primeros N puntos quietos
    gyro_data : np.ndarray
        Array (N, 3) con [gx, gy, gz] de primeros N puntos quietos
    sample_rate : float
        Frecuencia de muestreo en Hz
    
    Retorna:
    --------
    Dict con:
        - gravity_ref: Vector de gravedad (como antes)
        - g_magnitude: Magnitud de gravedad
        - roll_offset: Offset de roll cuando animal está quieto
        - pitch_offset: Offset de pitch cuando animal está quieto
        - gyro_bias: Bias del giroscopio [gx, gy, gz]
    
    Ejemplo:
    --------
    >>> orientation = calibrate_orientation_with_gyro(accel[:500], gyro[:500])
    >>> print(f"Roll inicial: {np.degrees(orientation['roll_offset']):.1f}°")
    >>> print(f"Pitch inicial: {np.degrees(orientation['pitch_offset']):.1f}°")
    """
    
    # 1. Calibración de gravedad (como antes)
    gravity_raw = np.mean(accel_data, axis=0)
    g_magnitude = np.linalg.norm(gravity_raw)
    gravity_ref = gravity_raw / g_magnitude
    
    # 2. Estimar roll y pitch inicial (postura de reposo)
    roll_offset, pitch_offset = estimate_orientation_from_accel(gravity_raw, g_magnitude)
    
    # 3. Calibrar bias del giroscopio (debe ser ~0 cuando está quieto)
    gyro_bias = np.mean(gyro_data, axis=0)
    
    print("\n" + "="*60)
    print("CALIBRACIÓN AVANZADA CON GIROSCOPIO")
    print("="*60)
    print(f"Vector gravedad: [{gravity_ref[0]:.4f}, {gravity_ref[1]:.4f}, {gravity_ref[2]:.4f}]")
    print(f"Magnitud gravedad: {g_magnitude:.3f} m/s²")
    print(f"Roll inicial: {np.degrees(roll_offset):+.2f}°")
    print(f"Pitch inicial: {np.degrees(pitch_offset):+.2f}°")
    print(f"Bias giroscopio: [{gyro_bias[0]:+.4f}, {gyro_bias[1]:+.4f}, {gyro_bias[2]:+.4f}] rad/s")
    print("="*60 + "\n")
    
    return {
        'gravity_ref': gravity_ref,
        'g_magnitude': g_magnitude,
        'roll_offset': roll_offset,
        'pitch_offset': pitch_offset,
        'gyro_bias': gyro_bias
    }


def compute_orientation_features(accel_window: np.ndarray,
                                gyro_window: np.ndarray,
                                calibration: Dict[str, any],
                                sample_rate: float = 50.0) -> Dict[str, float]:
    """
    Calcula features de orientación para una ventana de datos.
    
    Incluye roll, pitch, y velocidades angulares.
    
    Parámetros:
    -----------
    accel_window : np.ndarray
        Ventana de aceleraciones (N, 3)
    gyro_window : np.ndarray
        Ventana de giroscopio (N, 3)
    calibration : Dict
        Parámetros de calibración con gyro_bias
    sample_rate : float
        Frecuencia de muestreo
    
    Retorna:
    --------
    Dict con features:
        - mean_roll: Roll promedio en la ventana (radianes)
        - mean_pitch: Pitch promedio (radianes)
        - var_roll: Varianza de roll
        - var_pitch: Varianza de pitch
        - mean_gyro_x: Velocidad angular X promedio (rad/s)
        - mean_gyro_y: Velocidad angular Y promedio (rad/s)
        - mean_gyro_z: Velocidad angular Z promedio (rad/s)
        - var_gyro: Varianza total de velocidades angulares
        - is_turning: Boolean si está girando (yaw alto)
        - is_nodding: Boolean si mueve cabeza arriba/abajo (pitch alto)
        - is_tilting: Boolean si inclina lateralmente (roll alto)
    """
    
    # Remover bias del giroscopio
    gyro_corrected = gyro_window - calibration['gyro_bias']
    
    # Calcular roll y pitch para cada muestra
    rolls = []
    pitches = []
    for accel in accel_window:
        roll, pitch = estimate_orientation_from_accel(accel, calibration['g_magnitude'])
        rolls.append(roll)
        pitches.append(pitch)
    
    rolls = np.array(rolls)
    pitches = np.array(pitches)
    
    # Remover offset de calibración
    rolls -= calibration['roll_offset']
    pitches -= calibration['pitch_offset']
    
    # Features básicas
    features = {
        # Orientación promedio
        'mean_roll': np.mean(rolls),
        'mean_pitch': np.mean(pitches),
        
        # Variabilidad de orientación
        'var_roll': np.var(rolls),
        'var_pitch': np.var(pitches),
        'std_roll': np.std(rolls),
        'std_pitch': np.std(pitches),
        
        # Velocidades angulares (giroscopio)
        'mean_gyro_x': np.mean(gyro_corrected[:, 0]),  # Roll rate
        'mean_gyro_y': np.mean(gyro_corrected[:, 1]),  # Pitch rate
        'mean_gyro_z': np.mean(gyro_corrected[:, 2]),  # Yaw rate
        
        # Varianza de velocidades angulares
        'var_gyro_x': np.var(gyro_corrected[:, 0]),
        'var_gyro_y': np.var(gyro_corrected[:, 1]),
        'var_gyro_z': np.var(gyro_corrected[:, 2]),
        'var_gyro_total': np.var(np.linalg.norm(gyro_corrected, axis=1)),
        
        # Magnitudes máximas
        'max_gyro_x': np.max(np.abs(gyro_corrected[:, 0])),
        'max_gyro_y': np.max(np.abs(gyro_corrected[:, 1])),
        'max_gyro_z': np.max(np.abs(gyro_corrected[:, 2])),
    }
    
    # Detecciones booleanas (umbrales típicos)
    TURN_THRESHOLD = 0.5  # rad/s para yaw
    NOD_THRESHOLD = 0.8   # rad/s para pitch
    TILT_THRESHOLD = 0.5  # rad/s para roll
    
    features['is_turning'] = features['max_gyro_z'] > TURN_THRESHOLD
    features['is_nodding'] = features['max_gyro_y'] > NOD_THRESHOLD
    features['is_tilting'] = features['max_gyro_x'] > TILT_THRESHOLD
    
    return features


def classify_with_orientation(accel_features: Dict[str, float],
                              orientation_features: Dict[str, float],
                              intensity_params: Dict[str, float] = None) -> str:
    """
    Clasificador extendido que usa orientación y giroscopio.
    
    Permite detectar comportamientos más específicos.
    
    Comportamientos adicionales detectables:
    ----------------------------------------
    - HEAD_TURN: Giro de cabeza (yaw alto, poco movimiento traslacional)
    - SCRATCHING: Rascarse (roll y pitch altos, movimiento irregular)
    - ALERT: Alerta (pitch hacia arriba sostenido, poco movimiento)
    - LYING_LEFT/RIGHT: Hechado a izquierda/derecha (roll extremo)
    """
    
    # Usar clasificador base para comportamientos principales
    from .classifier import classify_relative
    base_behavior = classify_relative(accel_features)
    
    # Refinar con información de orientación
    
    # CASO 1: Si está muy inclinado lateralmente → distinguir lado
    if base_behavior == 'RESTING':
        mean_roll = orientation_features['mean_roll']
        if mean_roll > 0.8:  # ~45° a la derecha
            return 'LYING_RIGHT'
        elif mean_roll < -0.8:  # ~45° a la izquierda
            return 'LYING_LEFT'
    
    # CASO 2: Movimiento principalmente rotacional
    if orientation_features['is_turning'] and not orientation_features['is_nodding']:
        if accel_features['var_total'] < 0.2:  # Poco movimiento traslacional
            return 'HEAD_TURN'
    
    # CASO 3: Pitch alto sostenido sin mucho movimiento
    mean_pitch = orientation_features['mean_pitch']
    if abs(mean_pitch) > 0.5 and accel_features['var_total'] < 0.15:
        if mean_pitch > 0:
            return 'HEAD_UP'  # Alerta o mirando algo
        else:
            return 'HEAD_DOWN'  # Olfateando o comiendo del suelo
    
    # CASO 4: Movimiento errático en múltiples ejes
    if (orientation_features['is_nodding'] and 
        orientation_features['is_tilting'] and
        orientation_features['var_gyro_total'] > 2.0):
        return 'SCRATCHING'
    
    # Si no hay detección especial, retornar clasificación base
    return base_behavior


# ═══════════════════════════════════════════════════════════
# FUNCIONES DE UTILIDAD
# ═══════════════════════════════════════════════════════════

def degrees_to_readable(roll: float, pitch: float, yaw: float = 0) -> str:
    """
    Convierte ángulos a descripción legible.
    
    Ejemplo:
    --------
    >>> desc = degrees_to_readable(np.radians(15), np.radians(-30))
    >>> print(desc)
    "Inclinado 15° a la derecha, cabeza 30° abajo"
    """
    roll_deg = np.degrees(roll)
    pitch_deg = np.degrees(pitch)
    yaw_deg = np.degrees(yaw)
    
    parts = []
    
    # Roll (lateral)
    if abs(roll_deg) > 5:
        direction = "derecha" if roll_deg > 0 else "izquierda"
        parts.append(f"Inclinado {abs(roll_deg):.0f}° a la {direction}")
    
    # Pitch (adelante/atrás)
    if abs(pitch_deg) > 5:
        direction = "abajo" if pitch_deg < 0 else "arriba"
        parts.append(f"Cabeza {abs(pitch_deg):.0f}° {direction}")
    
    # Yaw (rotación)
    if abs(yaw_deg) > 5:
        direction = "derecha" if yaw_deg > 0 else "izquierda"
        parts.append(f"Rotado {abs(yaw_deg):.0f}° a la {direction}")
    
    if not parts:
        return "Orientación neutra"
    
    return ", ".join(parts)
