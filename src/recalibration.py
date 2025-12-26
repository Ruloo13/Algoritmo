"""
Módulo de Recalibración Automática
===================================

Detecta cambios en la orientación del collar y recalibra automáticamente
para mantener la precisión durante todo el día.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from . import config
from .calibration import calibrate_orientation


def detect_orientation_drift(current_gravity: np.ndarray,
                             reference_gravity: np.ndarray,
                             threshold_degrees: float = 15.0) -> Tuple[bool, float]:
    """
    Detecta si la orientación del collar ha cambiado significativamente.
    
    Compara el vector de gravedad actual con la referencia para determinar
    si el collar se ha movido lo suficiente como para requerir recalibración.
    
    Parámetros:
    -----------
    current_gravity : np.ndarray
        Vector de gravedad actual (normalizado, shape=(3,))
    reference_gravity : np.ndarray
        Vector de gravedad de referencia (normalizado, shape=(3,))
    threshold_degrees : float
        Ángulo máximo de desviación permitido en grados (default: 15°)
    
    Retorna:
    --------
    Tuple[bool, float]
        - needs_recalibration: True si se requiere recalibración
        - angle_drift: Ángulo de desviación en grados
    
    Ejemplo:
    --------
    >>> ref = np.array([0.0, 0.0, 1.0])  # Gravedad inicial
    >>> curr = np.array([0.259, 0.0, 0.966])  # Girado ~15°
    >>> needs_recal, angle = detect_orientation_drift(curr, ref, threshold_degrees=10)
    >>> print(f"Desviación: {angle:.1f}°, Recalibrar: {needs_recal}")
    """
    # Normalizar vectores por seguridad
    current_gravity = current_gravity / np.linalg.norm(current_gravity)
    reference_gravity = reference_gravity / np.linalg.norm(reference_gravity)
    
    # Calcular ángulo entre vectores usando producto punto
    # cos(θ) = a·b / (|a||b|)
    cos_angle = np.dot(current_gravity, reference_gravity)
    
    # Limitar a [-1, 1] para evitar errores numéricos
    cos_angle = np.clip(cos_angle, -1.0, 1.0)
    
    # Convertir a grados
    angle_rad = np.arccos(cos_angle)
    angle_deg = np.degrees(angle_rad)
    
    needs_recalibration = angle_deg > threshold_degrees
    
    return needs_recalibration, angle_deg


def should_recalibrate(current_time: float,
                       last_calibration_time: float,
                       recalibration_interval_hours: float = 6.0) -> bool:
    """
    Determina si ha pasado suficiente tiempo para una recalibración programada.
    
    Parámetros:
    -----------
    current_time : float
        Timestamp actual (segundos desde epoch)
    last_calibration_time : float
        Timestamp de la última calibración (segundos desde epoch)
    recalibration_interval_hours : float
        Intervalo de recalibración en horas (default: 6 horas)
    
    Retorna:
    --------
    bool
        True si debe recalibrarse
    
    Ejemplo:
    --------
    >>> last_cal = 1000.0
    >>> current = 1000.0 + (7 * 3600)  # 7 horas después
    >>> should_recalibrate(current, last_cal, recalibration_interval_hours=6)
    True
    """
    time_elapsed_hours = (current_time - last_calibration_time) / 3600.0
    return time_elapsed_hours >= recalibration_interval_hours


def find_recalibration_windows(accel_data: np.ndarray,
                               timestamps: np.ndarray,
                               window_size: int = 100,
                               stillness_threshold: float = None) -> List[Dict]:
    """
    Encuentra períodos de quietud válidos para recalibración a lo largo del día.
    
    Busca ventanas donde el animal está quieto y puede usarse para recalibrar
    la orientación del collar.
    
    Parámetros:
    -----------
    accel_data : np.ndarray
        Datos completos del acelerómetro (N, 3)
    timestamps : np.ndarray
        Timestamps correspondientes (N,)
    window_size : int
        Tamaño de ventana para buscar quietud (default: 100 muestras = 10 seg)
    stillness_threshold : float, opcional
        Umbral de varianza para considerar quietud (usa config si None)
    
    Retorna:
    --------
    List[Dict]
        Lista de ventanas válidas, cada una con:
        - 'start_idx': Índice de inicio
        - 'end_idx': Índice de fin
        - 'timestamp': Timestamp del inicio
        - 'variance': Varianza total de la ventana
        - 'magnitude': Magnitud de gravedad detectada
    
    Ejemplo:
    --------
    >>> recal_windows = find_recalibration_windows(accel_data, timestamps)
    >>> print(f"Encontradas {len(recal_windows)} ventanas de recalibración")
    >>> for w in recal_windows[:3]:
    ...     print(f"  T={w['timestamp']:.1f}s, var={w['variance']:.2f}")
    """
    if stillness_threshold is None:
        stillness_threshold = config.STILLNESS_THRESHOLD
    
    valid_windows = []
    MIN_GRAVITY = 800   # miliG
    MAX_GRAVITY = 1200  # miliG
    
    # Buscar ventanas deslizantes con overlap del 50%
    step = window_size // 2
    
    for i in range(0, len(accel_data) - window_size, step):
        window = accel_data[i:i+window_size]
        
        # Calcular varianza total
        variances = np.var(window, axis=0)
        total_variance = np.sum(variances)
        
        # Calcular magnitud de gravedad
        gravity_mean = np.mean(window, axis=0)
        magnitude = np.linalg.norm(gravity_mean)
        
        # Verificar criterios de quietud
        if (total_variance < stillness_threshold and
            MIN_GRAVITY <= magnitude <= MAX_GRAVITY):
            
            valid_windows.append({
                'start_idx': i,
                'end_idx': i + window_size,
                'timestamp': timestamps[i],
                'variance': total_variance,
                'magnitude': magnitude
            })
    
    return valid_windows


def adaptive_recalibration(accel_data: np.ndarray,
                          timestamps: np.ndarray,
                          recalibration_interval_hours: float = 6.0,
                          drift_threshold_degrees: float = 15.0) -> Dict[float, Dict]:
    """
    Sistema completo de recalibración adaptativa.
    
    Busca períodos de quietud cada N horas y recalibra la orientación del collar
    si detecta desviación significativa.
    
    Estrategia:
    -----------
    1. Calibración inicial en t=0
    2. Cada N horas, buscar período de quietud cercano
    3. Si hay desviación > threshold, recalibrar
    4. Retornar múltiples calibraciones con sus timestamps
    
    Parámetros:
    -----------
    accel_data : np.ndarray
        Datos completos del acelerómetro (N, 3)
    timestamps : np.ndarray
        Timestamps correspondientes (N,)
    recalibration_interval_hours : float
        Intervalo entre recalibraciones en horas (default: 6)
    drift_threshold_degrees : float
        Umbral de desviación para recalibrar (default: 15°)
    
    Retorna:
    --------
    Dict[float, Dict]
        Diccionario con timestamp como clave y calibración como valor:
        {
            timestamp1: {
                'gravity_ref': np.ndarray,
                'g_magnitude': float,
                'drift_angle': float,
                'reason': str  # 'initial', 'scheduled', 'drift_detected'
            },
            timestamp2: {...},
            ...
        }
    
    Ejemplo:
    --------
    >>> calibrations = adaptive_recalibration(accel_data, timestamps, 
    ...                                       recalibration_interval_hours=6)
    >>> print(f"Realizadas {len(calibrations)} calibraciones")
    >>> for ts, cal in calibrations.items():
    ...     print(f"  T={ts:.1f}h: {cal['reason']}, drift={cal['drift_angle']:.1f}°")
    """
    print("\n" + "="*70)
    print("SISTEMA DE RECALIBRACIÓN ADAPTATIVA")
    print("="*70)
    print(f"Intervalo de recalibración: {recalibration_interval_hours:.1f} horas")
    print(f"Umbral de desviación: {drift_threshold_degrees:.1f}°")
    
    calibrations = {}
    
    # 1. Calibración inicial
    print("\n[1] Calibración inicial...")
    gravity_ref, g_magnitude = calibrate_orientation(accel_data[:1000])
    
    calibrations[timestamps[0]] = {
        'gravity_ref': gravity_ref,
        'g_magnitude': g_magnitude,
        'drift_angle': 0.0,
        'reason': 'initial'
    }
    
    last_calibration_time = timestamps[0]
    last_gravity_ref = gravity_ref
    
    # 2. Encontrar todas las ventanas de quietud válidas
    print("\n[2] Buscando períodos de quietud para recalibración...")
    quiet_windows = find_recalibration_windows(accel_data, timestamps)
    print(f"✓ Encontradas {len(quiet_windows)} ventanas válidas de quietud")
    
    if len(quiet_windows) == 0:
        print("⚠️  No se encontraron períodos de quietud adicionales")
        return calibrations
    
    # 3. Recalibrar periódicamente
    print("\n[3] Evaluando necesidad de recalibración periódica...")
    
    duration_hours = (timestamps[-1] - timestamps[0]) / 3600.0
    expected_recals = int(duration_hours / recalibration_interval_hours)
    print(f"Duración total: {duration_hours:.1f} horas")
    print(f"Recalibraciones esperadas: {expected_recals}")
    
    recal_count = 0
    
    for window in quiet_windows:
        window_time = window['timestamp']
        
        # Verificar si ha pasado suficiente tiempo
        if should_recalibrate(window_time, last_calibration_time, 
                             recalibration_interval_hours):
            
            # Extraer datos de la ventana
            start_idx = window['start_idx']
            end_idx = window['end_idx']
            window_data = accel_data[start_idx:end_idx]
            
            # Calibrar nueva orientación
            try:
                new_gravity_ref, new_g_magnitude = calibrate_orientation(window_data)
                
                # Detectar drift
                needs_recal, drift_angle = detect_orientation_drift(
                    new_gravity_ref, last_gravity_ref, drift_threshold_degrees
                )
                
                # Determinar razón
                if needs_recal:
                    reason = 'drift_detected'
                    action = "RECALIBRADO"
                else:
                    reason = 'scheduled'
                    action = "Actualizado"
                
                # Guardar calibración
                calibrations[window_time] = {
                    'gravity_ref': new_gravity_ref,
                    'g_magnitude': new_g_magnitude,
                    'drift_angle': drift_angle,
                    'reason': reason
                }
                
                # Actualizar referencia
                last_calibration_time = window_time
                last_gravity_ref = new_gravity_ref
                recal_count += 1
                
                hours_elapsed = (window_time - timestamps[0]) / 3600.0
                print(f"  ✓ {action} en T={hours_elapsed:.1f}h (desviación: {drift_angle:.1f}°)")
                
            except Exception as e:
                print(f"  ⚠️  Error en recalibración: {e}")
                continue
    
    print(f"\n✓ Completadas {recal_count} recalibraciones adicionales")
    print("="*70)
    
    return calibrations


def get_calibration_for_timestamp(timestamp: float,
                                  calibrations: Dict[float, Dict]) -> Dict:
    """
    Obtiene la calibración válida para un timestamp dado.
    
    Busca la calibración más reciente anterior o igual al timestamp.
    
    Parámetros:
    -----------
    timestamp : float
        Timestamp para el cual buscar calibración
    calibrations : Dict[float, Dict]
        Diccionario de calibraciones retornado por adaptive_recalibration
    
    Retorna:
    --------
    Dict
        Calibración válida con 'gravity_ref', 'g_magnitude', etc.
    
    Ejemplo:
    --------
    >>> cal = get_calibration_for_timestamp(10800.0, calibrations)  # 3 horas
    >>> print(f"Usando calibración de T={cal['timestamp']:.1f}h")
    """
    # Ordenar calibraciones por timestamp
    sorted_times = sorted(calibrations.keys())
    
    # Buscar la calibración más reciente <= timestamp
    valid_calibration = None
    for cal_time in sorted_times:
        if cal_time <= timestamp:
            valid_calibration = calibrations[cal_time]
        else:
            break
    
    # Si no se encuentra, usar la primera (inicial)
    if valid_calibration is None:
        valid_calibration = calibrations[sorted_times[0]]
    
    return valid_calibration
