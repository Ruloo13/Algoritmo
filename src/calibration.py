"""
Módulo de Calibración
=====================

Implementa las dos fases de calibración del algoritmo:
- Fase 1: Calibración estática de orientación
- Fase 2: Calibración dinámica de intensidad
"""

import numpy as np
import pandas as pd
from typing import Tuple, Dict
from . import config
from .utils import find_stillest_window, create_windows


def calibrate_orientation(accel_data_initial: np.ndarray) -> Tuple[np.ndarray, float]:
    """
    FASE 1: Calibración Estática de Orientación
    
    Determina el vector de gravedad para establecer el sistema de coordenadas del collar.
    El animal debe estar quieto durante los primeros segundos de captura.
    
    Parámetros:
    -----------
    accel_data_initial : np.ndarray
        Array de shape (N, 3) con N ≥ 500 muestras de aceleraciones iniciales
        Columnas: [accel_x, accel_y, accel_z]
    
    Retorna:
    --------
    Tuple[np.ndarray, float]
        - gravity_ref: Vector unitario (3,) que define "ABAJO" del animal
        - g_magnitude: Magnitud de la gravedad (debería ser ~9.8 m/s² o ~1.0 g)
    
    Ejemplo:
    --------
    >>> accel_data = np.random.rand(500, 3) * 0.05 + [0, 0, 9.8]  # Animal quieto
    >>> gravity_ref, g_mag = calibrate_orientation(accel_data)
    >>> print(f"Gravedad apunta hacia: {gravity_ref}")
    >>> print(f"Magnitud: {g_mag:.2f} m/s²")
    """
    print("\n" + "="*60)
    print("FASE 1: CALIBRACIÓN DE ORIENTACIÓN")
    print("="*60)
    
    # Parámetros de validación
    MIN_EXPECTED_GRAVITY = 800   # miliG (0.8g - mínimo aceptable)
    MAX_EXPECTED_GRAVITY = 1200  # miliG (1.2g - máximo aceptable)
    WINDOW_SIZE = 100  # Muestras por ventana de calibración (10 segundos a 10 Hz)
    MAX_SEARCH_WINDOWS = 600  # Máximo 600 ventanas = 60,000 muestras = 100 minutos a 10 Hz
    
    best_window = None
    best_magnitude = None
    best_variance = float('inf')
    
    # Buscar ventanas deslizantes hasta encontrar una calibración válida
    num_windows = min(len(accel_data_initial) - WINDOW_SIZE, MAX_SEARCH_WINDOWS)
    
    print(f"Buscando período de reposo válido en {num_windows} ventanas...")
    
    for i in range(0, num_windows, WINDOW_SIZE // 2):  # Ventanas con 50% overlap
        window = accel_data_initial[i:i+WINDOW_SIZE]
        
        # Calcular varianza y magnitud
        variances = np.var(window, axis=0)
        total_variance = np.sum(variances)
        
        gravity_ref_raw = np.mean(window, axis=0)
        magnitude = np.linalg.norm(gravity_ref_raw)
        
        # Verificar si cumple con criterios
        if (total_variance < config.STILLNESS_THRESHOLD and 
            MIN_EXPECTED_GRAVITY <= magnitude <= MAX_EXPECTED_GRAVITY):
            # Calibración válida encontrada
            best_window = window
            best_magnitude = magnitude
            best_variance = total_variance
            print(f"✓ Período de reposo válido encontrado en ventana {i//WINDOW_SIZE + 1}")
            print(f"  Varianza: {total_variance:.2f}, Magnitud: {magnitude:.2f} miliG")
            break
        
        # Guardar la mejor ventana encontrada hasta ahora
        if total_variance < best_variance and MIN_EXPECTED_GRAVITY <= magnitude <= MAX_EXPECTED_GRAVITY:
            best_window = window
            best_magnitude = magnitude
            best_variance = total_variance
        
        # Progreso cada 50 ventanas
        if i % (50 * WINDOW_SIZE // 2) == 0 and i > 0:
            print(f"  Buscando... ventana {i//(WINDOW_SIZE//2)}/{num_windows//(WINDOW_SIZE//2)} (mejor varianza: {best_variance:.2f})")
    
    # Si no se encontró ninguna ventana válida, usar la mejor disponible con advertencia
    if best_window is None:
        print("⚠️  ADVERTENCIA CRÍTICA: No se encontró período de reposo válido en todo el dataset")
        print("   Usando ventana con menor varianza, pero magnitud de gravedad fuera de rango")
        best_window = find_stillest_window(accel_data_initial, window_size=WINDOW_SIZE)
        gravity_ref_raw = np.mean(best_window, axis=0)
        best_magnitude = np.linalg.norm(gravity_ref_raw)
        best_variance = np.sum(np.var(best_window, axis=0))
    
    # Calcular parámetros finales con la mejor ventana
    variances = np.var(best_window, axis=0)
    print(f"\nVarianza por eje: X={variances[0]:.6f}, Y={variances[1]:.6f}, Z={variances[2]:.6f}")
    print(f"Varianza total: {best_variance:.6f}")
    
    gravity_ref_raw = np.mean(best_window, axis=0)
    print(f"Aceleración promedio (cruda): [{gravity_ref_raw[0]:.4f}, {gravity_ref_raw[1]:.4f}, {gravity_ref_raw[2]:.4f}]")
    
    # Normalizar a vector unitario
    gravity_ref = gravity_ref_raw / best_magnitude
    g_magnitude = best_magnitude
    
    # Validar resultado final
    if MIN_EXPECTED_GRAVITY <= g_magnitude <= MAX_EXPECTED_GRAVITY:
        print(f"\n✓ Calibración EXITOSA")
    else:
        print(f"\n⚠️  Calibración DUDOSA - Magnitud fuera de rango esperado")
    
    print(f"✓ Vector de gravedad (normalizado): [{gravity_ref[0]:.4f}, {gravity_ref[1]:.4f}, {gravity_ref[2]:.4f}]")
    print(f"✓ Magnitud de gravedad: {g_magnitude:.4f} miliG (esperado: 800-1200)")
    print(f"✓ Vector 'ARRIBA': [{-gravity_ref[0]:.4f}, {-gravity_ref[1]:.4f}, {-gravity_ref[2]:.4f}]")
    print("="*60 + "\n")
    
    return gravity_ref, g_magnitude


def calibrate_intensity(accel_data_extended: np.ndarray, 
                       gravity_ref: np.ndarray, 
                       g_magnitude: float) -> Dict[str, float]:
    """
    FASE 2: Calibración Dinámica de Intensidad
    
    Normaliza las intensidades de movimiento para ese animal específico.
    Detecta automáticamente períodos de diferentes comportamientos y calcula
    valores de referencia individuales.
    
    Parámetros:
    -----------
    accel_data_extended : np.ndarray
        Array de 1-2 horas de datos (shape: [N, 3])
        Recomendado: N = 360000 (2 horas a 50Hz)
    gravity_ref : np.ndarray
        Vector de gravedad de Fase 1 (shape: [3,])
    g_magnitude : float
        Magnitud de gravedad de Fase 1
    
    Retorna:
    --------
    Dict[str, float]
        Diccionario con valores de referencia:
        - baseline_var: Varianza baseline (reposo)
        - baseline_mean: Media baseline (reposo)
        - grazing_var: Varianza típica de pastoreo
        - grazing_mean: Media típica de pastoreo
        - walking_var: Varianza típica de caminata
        - walking_mean: Media típica de caminata
        - scale_factor: Factor de escala (1 / baseline_var)
    
    Ejemplo:
    --------
    >>> # Después de calibrar orientación
    >>> extended_data = load_extended_data()  # 2 horas
    >>> params = calibrate_intensity(extended_data, gravity_ref, g_mag)
    >>> print(f"Baseline: {params['baseline_var']:.4f}")
    """
    print("\n" + "="*60)
    print("FASE 2: CALIBRACIÓN DINÁMICA DE INTENSIDAD")
    print("="*60)
    print(f"Datos de calibración: {len(accel_data_extended)} muestras ({len(accel_data_extended)/config.SAMPLE_RATE/60:.1f} minutos)")
    
    # Importar aquí para evitar dependencias circulares
    from .processing import decompose_accelerations
    
    # 1. Procesar todos los datos en ventanas
    windows = create_windows(accel_data_extended, window_size=config.WINDOW_SIZE)
    print(f"Ventanas creadas: {len(windows)}")
    
    # 2. Para cada ventana, calcular features básicas
    all_features = []
    print("Procesando ventanas para calibración...")
    
    for i, window in enumerate(windows):
        if i % 100 == 0:
            print(f"  Procesadas {i}/{len(windows)} ventanas ({100*i/len(windows):.1f}%)", end='\r')
        
        # Descomponer aceleraciones
        components = decompose_accelerations(window, gravity_ref, g_magnitude)
        
        # Calcular varianzas y medias
        features = {
            'var_vertical': np.var(components['vertical']),
            'var_horizontal': np.var(components['horizontal']),
            'var_total': np.var(components['total']),
            'mean_total': np.mean(components['total'])
        }
        all_features.append(features)
    
    print(f"  Procesadas {len(windows)}/{len(windows)} ventanas (100.0%)  ")
    
    features_df = pd.DataFrame(all_features)
    
    # 3. Identificar automáticamente períodos de baja actividad (rumia/descanso)
    print("\nIdentificando períodos de comportamiento...")
    
    quiet_threshold = features_df['var_total'].quantile(0.25)
    quiet_windows = features_df[features_df['var_total'] < quiet_threshold]
    
    baseline_variance = quiet_windows['var_total'].median()
    baseline_mean = quiet_windows['mean_total'].median()
    
    print(f"  Períodos de REPOSO: {len(quiet_windows)} ventanas (25% más quietas)")
    print(f"    Varianza baseline: {baseline_variance:.6f}")
    print(f"    Media baseline: {baseline_mean:.6f}")
    
    # 4. Identificar períodos de actividad moderada (pastoreo típico)
    active_threshold_low = features_df['var_total'].quantile(0.5)
    active_windows = features_df[
        (features_df['var_total'] > active_threshold_low) &
        (features_df['var_vertical'] > features_df['var_horizontal'])
    ]
    
    if len(active_windows) > 0:
        grazing_variance = active_windows['var_total'].median()
        grazing_mean = active_windows['mean_total'].median()
    else:
        print("  ⚠️  No se detectaron períodos claros de pastoreo, usando estimación")
        grazing_variance = features_df['var_total'].quantile(0.60)
        grazing_mean = features_df['mean_total'].quantile(0.60)
    
    print(f"  Períodos de PASTOREO: {len(active_windows)} ventanas (predominio vertical)")
    print(f"    Varianza pastoreo: {grazing_variance:.6f}")
    print(f"    Media pastoreo: {grazing_mean:.6f}")
    
    # 5. Identificar períodos de alta actividad (caminata)
    very_active_threshold = features_df['var_total'].quantile(0.90)
    very_active = features_df[features_df['var_total'] > very_active_threshold]
    
    walking_variance = very_active['var_total'].median()
    walking_mean = very_active['mean_total'].median()
    
    print(f"  Períodos de CAMINATA: {len(very_active)} ventanas (10% más activas)")
    print(f"    Varianza caminata: {walking_variance:.6f}")
    print(f"    Media caminata: {walking_mean:.6f}")
    
    # 6. Construir parámetros de normalización
    intensity_params = {
        'baseline_var': baseline_variance,
        'baseline_mean': baseline_mean,
        'grazing_var': grazing_variance,
        'grazing_mean': grazing_mean,
        'walking_var': walking_variance,
        'walking_mean': walking_mean,
        'scale_factor': 1.0 / baseline_variance if baseline_variance > 0 else 1.0
    }
    
    print("\n✓ Calibración de intensidad completada")
    print(f"  Ratio Pastoreo/Reposo: {grazing_variance/baseline_variance:.2f}x")
    print(f"  Ratio Caminata/Reposo: {walking_variance/baseline_variance:.2f}x")
    print(f"  Factor de escala: {intensity_params['scale_factor']:.4f}")
    print("="*60 + "\n")
    
    return intensity_params


def save_calibration_params(gravity_ref: np.ndarray, 
                           g_magnitude: float, 
                           intensity_params: Dict[str, float],
                           filepath: str) -> None:
    """
    Guarda los parámetros de calibración en un archivo para uso posterior.
    
    Parámetros:
    -----------
    gravity_ref : np.ndarray
        Vector de gravedad
    g_magnitude : float
        Magnitud de gravedad
    intensity_params : Dict[str, float]
        Parámetros de intensidad
    filepath : str
        Ruta donde guardar el archivo
    """
    import json
    
    calibration_data = {
        'gravity_ref': gravity_ref.tolist(),
        'g_magnitude': float(g_magnitude),
        'intensity_params': intensity_params,
        'sample_rate': config.SAMPLE_RATE,
        'window_size': config.WINDOW_SIZE
    }
    
    with open(filepath, 'w') as f:
        json.dump(calibration_data, f, indent=2)
    
    print(f"✓ Parámetros de calibración guardados en: {filepath}")


def load_calibration_params(filepath: str) -> Tuple[np.ndarray, float, Dict[str, float]]:
    """
    Carga parámetros de calibración desde un archivo.
    
    Parámetros:
    -----------
    filepath : str
        Ruta del archivo de calibración
    
    Retorna:
    --------
    Tuple[np.ndarray, float, Dict[str, float]]
        - gravity_ref
        - g_magnitude
        - intensity_params
    """
    import json
    
    with open(filepath, 'r') as f:
        calibration_data = json.load(f)
    
    gravity_ref = np.array(calibration_data['gravity_ref'])
    g_magnitude = calibration_data['g_magnitude']
    intensity_params = calibration_data['intensity_params']
    
    print(f"✓ Parámetros de calibración cargados desde: {filepath}")
    
    return gravity_ref, g_magnitude, intensity_params


def calibrate_gyro_intensity(gyro_data_extended: np.ndarray,
                            accel_data_extended: np.ndarray,
                            gravity_ref: np.ndarray,
                            g_magnitude: float,
                            gyro_bias: np.ndarray) -> Dict[str, float]:
    """
    Calibración dinámica del giroscopio (Fase 2b).
    
    Similar a calibrate_intensity() pero para datos de rotación.
    Detecta magnitudes típicas de rotación para cada comportamiento,
    permitiendo usar umbrales relativos independientes de la orientación del collar.
    
    Estrategia:
    1. Procesar primeras 2 horas en ventanas
    2. Identificar períodos por comportamiento usando acelerómetro
    3. Para cada comportamiento, calcular rotación típica
    4. Retornar parámetros de normalización
    
    Parámetros:
    -----------
    gyro_data_extended : np.ndarray
        Array (N, 3) con datos de giroscopio [gyro_x, gyro_y, gyro_z]
        Debe ser de al menos 2 horas (config.CALIBRATION_INTENSITY_SAMPLES)
    accel_data_extended : np.ndarray
        Array (N, 3) con datos de acelerómetro para identificar comportamientos
    gravity_ref : np.ndarray
        Vector unitario (3,) de calibración de orientación
    g_magnitude : float
        Magnitud de gravedad calibrada
    gyro_bias : np.ndarray
        Bias del giroscopio ya calibrado
    
    Retorna:
    --------
    Dict[str, float]
        Parámetros de calibración:
        - baseline_rotation: Magnitud angular típica en reposo (deg/s)
        - resting_var: Varianza de rotación en reposo
        - ruminating_rotation_mean: Magnitud angular típica en rumia
        - ruminating_rotation_var: Varianza de rotación en rumia
        - grazing_rotation_mean: Magnitud angular típica en pastoreo
        - grazing_rotation_var: Varianza de rotación en pastoreo
        - walking_rotation_mean: Magnitud angular típica en caminata
        - walking_rotation_var: Varianza de rotación en caminata
    """
    print("\n" + "="*60)
    print("FASE 2B: CALIBRACIÓN DINÁMICA DE GIROSCOPIO")
    print("="*60)
    print(f"Datos de calibración: {len(gyro_data_extended)} muestras")
    
    # Importar funciones necesarias
    from .processing import decompose_accelerations
    from .processing_gyro import (
        remove_gyro_bias,
        compute_gyro_magnitude,
        compute_gyro_decomposition
    )
    
    # 1. Procesar datos en ventanas
    windows_gyro = create_windows(gyro_data_extended, window_size=config.WINDOW_SIZE)
    windows_accel = create_windows(accel_data_extended, window_size=config.WINDOW_SIZE)
    
    print(f"Ventanas creadas: {len(windows_gyro)}")
    print("Procesando ventanas para calibración de giroscopio...")
    
    # 2. Para cada ventana, calcular features de gyro Y accel
    all_features = []
    
    for i, (gyro_window, accel_window) in enumerate(zip(windows_gyro, windows_accel)):
        if i % 100 == 0:
            print(f"  Procesadas {i}/{len(windows_gyro)} ventanas ({100*i/len(windows_gyro):.1f}%)", end='\r')
        
        # Remover bias del gyro
        gyro_window_calibrated = remove_gyro_bias(gyro_window, gyro_bias)
        
        # Calcular magnitud angular
        gyro_magnitude = compute_gyro_magnitude(gyro_window_calibrated)
        
        # Descomponer rotación en vertical/horizontal
        gyro_decomp = compute_gyro_decomposition(gyro_window_calibrated, gravity_ref)
        
        # Calcular features del acelerómetro para clasificar comportamiento
        accel_components = decompose_accelerations(accel_window, gravity_ref, g_magnitude)
        accel_var_total = np.var(accel_components['total'])
        accel_var_vert = np.var(accel_components['vertical'])
        accel_var_horiz = np.var(accel_components['horizontal'])
        
        features = {
            # Features de gyro
            'gyro_mean': np.mean(gyro_magnitude),
            'gyro_var': np.var(gyro_magnitude),
            'gyro_rotation_vertical_mean': np.mean(gyro_decomp['rotation_vertical']),
            'gyro_rotation_horizontal_mean': np.mean(np.abs(gyro_decomp['rotation_horizontal'])),
            'gyro_rotation_total_var': np.var(gyro_decomp['rotation_total']),
            # Features de accel para clasificar
            'accel_var_total': accel_var_total,
            'accel_var_vert': accel_var_vert,
            'accel_var_horiz': accel_var_horiz,
            'accel_ratio_vert_horiz': accel_var_vert / (accel_var_horiz + 1e-6)
        }
        all_features.append(features)
    
    print(f"  Procesadas {len(windows_gyro)}/{len(windows_gyro)} ventanas (100.0%)  ")
    
    features_df = pd.DataFrame(all_features)
    
    # 3. Identificar períodos de comportamiento usando ACELERÓMETRO
    print("\nIdentificando períodos de comportamiento...")
    
    # REPOSO: 25% más quietas
    quiet_threshold = features_df['accel_var_total'].quantile(0.25)
    resting_windows = features_df[features_df['accel_var_total'] < quiet_threshold]
    
    baseline_rotation = resting_windows['gyro_mean'].median()
    resting_var = resting_windows['gyro_var'].median()
    
    print(f"  Períodos de REPOSO: {len(resting_windows)} ventanas")
    print(f"    Rotación baseline: {baseline_rotation:.3f} deg/s")
    print(f"    Varianza: {resting_var:.3f}")
    
    # RUMIA/ACTIVIDAD MODERADA: Entre 25% y 50% de actividad con movimiento moderado
    moderate_low = features_df['accel_var_total'].quantile(0.25)
    moderate_high = features_df['accel_var_total'].quantile(0.50)
    ruminating_windows = features_df[
        (features_df['accel_var_total'] > moderate_low) &
        (features_df['accel_var_total'] < moderate_high)
    ]
    
    if len(ruminating_windows) > 0:
        ruminating_rotation_mean = ruminating_windows['gyro_mean'].median()
        ruminating_rotation_var = ruminating_windows['gyro_var'].median()
    else:
        ruminating_rotation_mean = baseline_rotation * 2.0
        ruminating_rotation_var = resting_var * 3.0
    
    print(f"  Períodos de RUMIA: {len(ruminating_windows)} ventanas")
    print(f"    Rotación media: {ruminating_rotation_mean:.3f} deg/s")
    print(f"    Varianza: {ruminating_rotation_var:.3f}")
    
    # PASTOREO: Actividad moderada-alta con predominio vertical
    grazing_low = features_df['accel_var_total'].quantile(0.50)
    grazing_windows = features_df[
        (features_df['accel_var_total'] > grazing_low) &
        (features_df['accel_ratio_vert_horiz'] > 1.0)
    ]
    
    if len(grazing_windows) > 0:
        grazing_rotation_mean = grazing_windows['gyro_mean'].median()
        grazing_rotation_var = grazing_windows['gyro_var'].median()
    else:
        grazing_rotation_mean = baseline_rotation * 3.0
        grazing_rotation_var = resting_var * 5.0
    
    print(f"  Períodos de PASTOREO: {len(grazing_windows)} ventanas")
    print(f"    Rotación media: {grazing_rotation_mean:.3f} deg/s")
    print(f"    Varianza: {grazing_rotation_var:.3f}")
    
    # CAMINATA: 10% más activas
    walking_threshold = features_df['accel_var_total'].quantile(0.90)
    walking_windows = features_df[features_df['accel_var_total'] > walking_threshold]
    
    if len(walking_windows) > 0:
        walking_rotation_mean = walking_windows['gyro_mean'].median()
        walking_rotation_var = walking_windows['gyro_var'].median()
    else:
        walking_rotation_mean = baseline_rotation * 4.0
        walking_rotation_var = resting_var * 8.0
    
    print(f"  Períodos de CAMINATA: {len(walking_windows)} ventanas")
    print(f"    Rotación media: {walking_rotation_mean:.3f} deg/s")
    print(f"    Varianza: {walking_rotation_var:.3f}")
    
    # 4. Construir parámetros de normalización
    gyro_intensity_params = {
        'baseline_rotation': baseline_rotation,
        'resting_var': resting_var,
        'ruminating_rotation_mean': ruminating_rotation_mean,
        'ruminating_rotation_var': ruminating_rotation_var,
        'grazing_rotation_mean': grazing_rotation_mean,
        'grazing_rotation_var': grazing_rotation_var,
        'walking_rotation_mean': walking_rotation_mean,
        'walking_rotation_var': walking_rotation_var,
        # Ratios para umbrales relativos
        'ratio_ruminating_resting': ruminating_rotation_mean / (baseline_rotation + 1e-6),
        'ratio_grazing_resting': grazing_rotation_mean / (baseline_rotation + 1e-6),
        'ratio_walking_resting': walking_rotation_mean / (baseline_rotation + 1e-6)
    }
    
    print("\n✓ Calibración de giroscopio completada")
    print(f"  Ratio Rumia/Reposo: {gyro_intensity_params['ratio_ruminating_resting']:.2f}x")
    print(f"  Ratio Pastoreo/Reposo: {gyro_intensity_params['ratio_grazing_resting']:.2f}x")
    print(f"  Ratio Caminata/Reposo: {gyro_intensity_params['ratio_walking_resting']:.2f}x")
    print("="*60 + "\n")
    
    return gyro_intensity_params

