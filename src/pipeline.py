"""
Pipeline Completo de Procesamiento
===================================

Integra todas las fases del algoritmo en un pipeline ejecutable.
"""

import numpy as np
import pandas as pd
from typing import Tuple, Dict, Optional
from pathlib import Path

from . import config
from .calibration import calibrate_orientation, calibrate_intensity, save_calibration_params
from .processing import decompose_accelerations, compute_window_features
from .classifier import classify_relative, classify_absolute, get_behavior_summary, print_classification_summary
from .utils import create_windows, validate_csv_format
from .post_processing import post_process_pipeline

# Importaciones opcionales para giroscopio
try:
    from . import config_gyro
    from .calibration import calibrate_gyro_intensity
    from .processing_gyro import (
        compute_window_features_with_gyro,
        calibrate_gyro_bias,
        remove_gyro_bias
    )
    from .classifier_gyro import (
        classify_with_gyro,
        classify_with_gyro_and_confidence,
        get_refinement_statistics,
        print_refinement_summary
    )
    GYRO_AVAILABLE = True
except ImportError:
    GYRO_AVAILABLE = False


def complete_pipeline(filepath: str, 
                     use_dynamic_calibration: bool = True,
                     save_results: bool = True,
                     output_dir: str = None,
                     use_gyro: bool = False) -> Tuple[pd.DataFrame, np.ndarray, Optional[Dict[str, float]]]:
    """
    Pipeline completo de procesamiento y clasificación de comportamiento animal.
    
    Ejecuta todas las fases del algoritmo:
    1. Carga de datos desde CSV
    2. Validación de formato
    3. Calibración de orientación (Fase 1)
    4. Calibración de intensidad (Fase 2) - opcional
    5. (Si use_gyro=True) Calibración de giroscopio
    6. Procesamiento de todas las ventanas
    7. Clasificación de comportamientos
    8. Generación de resultados y resumen
    
    Parámetros:
    -----------
    filepath : str
        Ruta al archivo CSV con datos del acelerómetro (y opcionalmente giroscopio)
        Debe contener columnas según config.CSV_COLUMN_*
    use_dynamic_calibration : bool, opcional (default: True)
        Si True, ejecuta calibración dinámica (Fase 2) y usa umbrales relativos
        Si False, solo ejecuta calibración de orientación y usa umbrales absolutos
    save_results : bool, opcional (default: True)
        Si True, guarda resultados en CSV y parámetros de calibración
    output_dir : str, opcional
        Directorio donde guardar resultados. Si None, usa config.RESULTS_DIR
    use_gyro : bool, opcional (default: False)
        Si True, usa datos del giroscopio para refinar clasificación
        Requiere que CSV tenga columnas gyro_x, gyro_y, gyro_z
    
    Retorna:
    --------
    Tuple[pd.DataFrame, np.ndarray, Optional[Dict[str, float]]]
        - results_df: DataFrame con clasificaciones y features por ventana
        - gravity_ref: Vector de gravedad calibrado
        - intensity_params: Parámetros de calibración dinámica (None si use_dynamic_calibration=False)
    
    Formato del CSV de entrada:
    ---------------------------
    Debe tener las siguientes columnas (configurables en config.py):
    - timestamp: Marca temporal (cualquier formato parseble por pandas)
    - accel_x: Aceleración en eje X
    - accel_y: Aceleración en eje Y
    - accel_z: Aceleración en eje Z
    - (opcional) gyro_x: Velocidad angular en eje X (deg/s)
    - (opcional) gyro_y: Velocidad angular en eje Y (deg/s)
    - (opcional) gyro_z: Velocidad angular en eje Z (deg/s)
    
    Formato del CSV de salida:
    --------------------------
    - timestamp: Marca temporal de inicio de ventana
    - behavior: Comportamiento clasificado
    - var_total, var_vertical, var_horizontal: Varianzas
    - mean_total, mean_vertical, mean_horizontal: Medias
    - std_total, std_vertical, std_horizontal: Desviaciones estándar
    - max_total, max_vertical: Valores máximos
    - ratio_vert_horiz: Ratio vertical/horizontal
    - (si calibración dinámica) var_*_normalized, ratio_vs_grazing, ratio_vs_walking
    - (si use_gyro=True) gyro_mean, gyro_var_*, gyro_rotation_*, gyro_peak_freq, etc.
    
    Ejemplo:
    --------
    >>> # Solo acelerómetro
    >>> results_df, gravity, intensity = complete_pipeline(
    ...     'data/raw/animal_001.csv',
    ...     use_dynamic_calibration=True
    ... )
    >>> 
    >>> # Con giroscopio
    >>> results_df, gravity, intensity = complete_pipeline(
    ...     'data/raw/animal_001_gyro.csv',
    ...     use_dynamic_calibration=True,
    ...     use_gyro=True
    ... )
    """
    
    print("\n" + "="*70)
    print("PIPELINE DE CLASIFICACIÓN DE COMPORTAMIENTO ANIMAL")
    print("="*70)
    print(f"Archivo de entrada: {filepath}")
    print(f"Calibración dinámica: {'SÍ' if use_dynamic_calibration else 'NO'}")
    print("="*70)
    
    # ===================================================================
    # PASO 1: Cargar datos
    # ===================================================================
    print("\n[1/8] Cargando datos...")
    
    try:
        data = pd.read_csv(filepath)
        print(f"✓ Datos cargados: {len(data)} muestras")
        print(f"  Columnas: {list(data.columns)}")
    except Exception as e:
        raise IOError(f"Error al cargar CSV: {e}")
    
    # Detectar si tiene datos de giroscopio
    has_gyro_data = all(col in data.columns for col in ['gyro_x', 'gyro_y', 'gyro_z'])
    
    # Validar coherencia entre use_gyro y datos disponibles
    if use_gyro and not has_gyro_data:
        print("⚠️  ADVERTENCIA: use_gyro=True pero el CSV no tiene columnas de giroscopio")
        print("   Se procesará solo con acelerómetro")
        use_gyro = False
    elif has_gyro_data and not use_gyro:
        print("ℹ️  Información: CSV tiene datos de giroscopio pero use_gyro=False")
        print("   Se procesará solo con acelerómetro")
    elif use_gyro and has_gyro_data:
        print("✓ Datos de giroscopio detectados - se usarán para clasificación")
        if not GYRO_AVAILABLE:
            print("⚠️  ERROR: Módulos de giroscopio no disponibles")
            print("   Se procesará solo con acelerómetro")
            use_gyro = False
    
    # Validar formato
    required_columns = [
        config.CSV_COLUMN_TIMESTAMP,
        config.CSV_COLUMN_ACCEL_X,
        config.CSV_COLUMN_ACCEL_Y,
        config.CSV_COLUMN_ACCEL_Z
    ]
    
    is_valid, error_msg = validate_csv_format(data, required_columns)
    if not is_valid:
        raise ValueError(f"Formato de CSV inválido: {error_msg}")
    
    print(f"✓ Formato validado correctamente")
    
    # Convertir columnas de aceleración a tipo numérico
    for col in [config.CSV_COLUMN_ACCEL_X, config.CSV_COLUMN_ACCEL_Y, config.CSV_COLUMN_ACCEL_Z]:
        data[col] = pd.to_numeric(data[col], errors='coerce')
    
    # Verificar si hay valores NaN después de la conversión
    if data[[config.CSV_COLUMN_ACCEL_X, config.CSV_COLUMN_ACCEL_Y, config.CSV_COLUMN_ACCEL_Z]].isna().any().any():
        print("⚠️  Advertencia: Algunos valores no pudieron convertirse a números y fueron reemplazados por NaN")
        # Rellenar NaN con interpolación lineal
        data[[config.CSV_COLUMN_ACCEL_X, config.CSV_COLUMN_ACCEL_Y, config.CSV_COLUMN_ACCEL_Z]] = \
            data[[config.CSV_COLUMN_ACCEL_X, config.CSV_COLUMN_ACCEL_Y, config.CSV_COLUMN_ACCEL_Z]].interpolate()
    
    # Extraer datos de aceleración
    accel_data = data[[
        config.CSV_COLUMN_ACCEL_X,
        config.CSV_COLUMN_ACCEL_Y,
        config.CSV_COLUMN_ACCEL_Z
    ]].values
    
    # Extraer datos de giroscopio si están disponibles
    gyro_data = None
    gyro_bias = None
    if use_gyro and has_gyro_data:
        gyro_data = data[[
            config_gyro.CSV_COLUMN_GYRO_X,
            config_gyro.CSV_COLUMN_GYRO_Y,
            config_gyro.CSV_COLUMN_GYRO_Z
        ]].values
        # Calibrar bias del giroscopio
        gyro_bias = calibrate_gyro_bias(gyro_data, method=config_gyro.GYRO_CALIBRATION_METHOD)
        print(f"✓ Giroscopio calibrado - bias: [{gyro_bias[0]:.3f}, {gyro_bias[1]:.3f}, {gyro_bias[2]:.3f}] deg/s")
    
    timestamps = data[config.CSV_COLUMN_TIMESTAMP].values
    
    print(f"  Duración: {len(accel_data)/config.SAMPLE_RATE:.1f} segundos ({len(accel_data)/config.SAMPLE_RATE/60:.1f} minutos)")
    
    # ===================================================================
    # PASO 2: Calibración de orientación (Fase 1) + Recalibración Adaptativa
    # ===================================================================
    print("\n[2/8] Ejecutando Fase 1: Calibración de Orientación...")
    
    # Importar módulo de recalibración
    from .recalibration import adaptive_recalibration, get_calibration_for_timestamp
    
    # Decidir si usar recalibración adaptativa
    duration_hours = len(accel_data) / config.SAMPLE_RATE / 3600.0
    use_adaptive_recal = (config.ENABLE_ADAPTIVE_RECALIBRATION and 
                          duration_hours >= config.RECALIBRATION_INTERVAL_HOURS)
    
    calibrations_dict = None
    
    if use_adaptive_recal:
        print(f"✓ Recalibración adaptativa ACTIVADA (duración: {duration_hours:.1f}h)")
        
        # Ejecutar sistema de recalibración adaptativa
        calibrations_dict = adaptive_recalibration(
            accel_data,
            timestamps,
            recalibration_interval_hours=config.RECALIBRATION_INTERVAL_HOURS,
            drift_threshold_degrees=config.RECALIBRATION_DRIFT_THRESHOLD
        )
        
        # Usar primera calibración como inicial
        first_timestamp = min(calibrations_dict.keys())
        gravity_ref = calibrations_dict[first_timestamp]['gravity_ref']
        g_magnitude = calibrations_dict[first_timestamp]['g_magnitude']
        
    else:
        # Calibración única tradicional
        if duration_hours < config.RECALIBRATION_INTERVAL_HOURS:
            print(f"ℹ️  Recalibración adaptativa desactivada (duración < {config.RECALIBRATION_INTERVAL_HOURS}h)")
        
        calibration_samples = min(config.CALIBRATION_ORIENTATION_SAMPLES, len(accel_data))
        gravity_ref, g_magnitude = calibrate_orientation(accel_data[:calibration_samples])
    
    # ===================================================================
    # PASO 3: Calibración dinámica (Fase 2) - Opcional
    # ===================================================================
    intensity_params = None
    gyro_intensity_params = None
    
    if use_dynamic_calibration:
        print("\n[3/8] Ejecutando Fase 2: Calibración Dinámica de Intensidad...")
        
        # Usar primeras 2 horas o todo el archivo si es más corto
        calibration_window = min(config.CALIBRATION_INTENSITY_SAMPLES, len(accel_data))
        
        if calibration_window < config.SAMPLE_RATE * 600:  # menos de 10 minutos
            print(f"⚠️  ADVERTENCIA: Datos insuficientes para calibración óptima")
            print(f"   Se recomienda al menos 10 minutos, disponibles: {calibration_window/config.SAMPLE_RATE/60:.1f} min")
        
        # Calibrar acelerómetro
        intensity_params = calibrate_intensity(
            accel_data[:calibration_window],
            gravity_ref,
            g_magnitude
        )
        
        # Calibrar giroscopio si está disponible
        if use_gyro and gyro_data is not None:
            gyro_intensity_params = calibrate_gyro_intensity(
                gyro_data[:calibration_window],
                accel_data[:calibration_window],
                gravity_ref,
                g_magnitude,
                gyro_bias
            )
    else:
        print("\n[3/7] Saltando calibración dinámica (se usarán umbrales absolutos)")
    
    # ===================================================================
    # PASO 4: Procesar todas las ventanas
    # ===================================================================
    print("\n[4/8] Procesando ventanas...")
    
    window_size = config.WINDOW_SIZE
    windows = create_windows(accel_data, window_size=window_size)
    
    # Crear ventanas de giroscopio si está disponible
    gyro_windows = None
    if use_gyro and gyro_data is not None:
        gyro_windows = create_windows(gyro_data, window_size=window_size)
    
    print(f"  Total de ventanas: {len(windows)}")
    print(f"  Tamaño de ventana: {window_size} muestras ({window_size/config.SAMPLE_RATE:.1f} seg)")
    
    results = []
    behaviors_accel_only = []  # Para comparar con/sin gyro
    recalibration_count = 0  # Contador de ventanas que usaron recalibración
    
    for i, window in enumerate(windows):
        # Mostrar progreso cada 10%
        if i % max(1, len(windows) // 10) == 0:
            progress = 100 * i / len(windows)
            print(f"  Progreso: {progress:.0f}% ({i}/{len(windows)} ventanas)", end='\r')
        
        # Calcular índice de timestamp
        window_start_idx = i * window_size
        timestamp = timestamps[window_start_idx]
        
        # Obtener calibración correcta para este timestamp (si hay recalibración adaptativa)
        if calibrations_dict is not None:
            current_calibration = get_calibration_for_timestamp(timestamp, calibrations_dict)
            current_gravity_ref = current_calibration['gravity_ref']
            current_g_magnitude = current_calibration['g_magnitude']
            
            # Verificar si cambió la calibración (para estadísticas)
            if not np.array_equal(current_gravity_ref, gravity_ref):
                recalibration_count += 1
                gravity_ref = current_gravity_ref
                g_magnitude = current_g_magnitude
        
        # Calcular features
        if use_gyro and gyro_windows is not None:
            # Features con giroscopio
            gyro_window = gyro_windows[i]
            features = compute_window_features_with_gyro(
                window, gyro_window, gravity_ref, g_magnitude, gyro_bias, intensity_params
            )
            
            # Clasificar con giroscopio
            if use_dynamic_calibration and intensity_params is not None:
                behavior = classify_with_gyro(features, use_relative=True, gyro_intensity_params=gyro_intensity_params)
                # Guardar clasificación solo con accel para comparación
                accel_only_behavior = classify_relative(features)
                behaviors_accel_only.append(accel_only_behavior)
            else:
                behavior = classify_with_gyro(features, use_relative=False, gyro_intensity_params=None)
                accel_only_behavior = classify_absolute(features)
                behaviors_accel_only.append(accel_only_behavior)
        else:
            # Features solo acelerómetro
            components = decompose_accelerations(window, gravity_ref, g_magnitude)
            features = compute_window_features(components, intensity_params)
            
            # Clasificar sin giroscopio
            if use_dynamic_calibration and intensity_params is not None:
                behavior = classify_relative(features)
            else:
                behavior = classify_absolute(features)
        
        # Guardar resultado
        result = {
            'timestamp': timestamp,
            'behavior': behavior,
            **features
        }
        results.append(result)
    
    print(f"  Progreso: 100% ({len(windows)}/{len(windows)} ventanas)  ")
    print("✓ Procesamiento completado")
    
    # Mostrar información de recalibración si se usó
    if calibrations_dict is not None and len(calibrations_dict) > 1:
        print(f"\n✓ Recalibración adaptativa aplicada:")
        print(f"  - Total de calibraciones: {len(calibrations_dict)}")
        print(f"  - Ventanas procesadas con diferentes calibraciones")
        
        # Mostrar resumen de calibraciones
        for i, (cal_time, cal_data) in enumerate(sorted(calibrations_dict.items()), 1):
            hours = (cal_time - timestamps[0]) / 3600.0
            print(f"    [{i}] T={hours:.1f}h - {cal_data['reason']} (drift: {cal_data['drift_angle']:.1f}°)")
    
    # ===================================================================
    # PASO 5: Crear DataFrame de resultados (ANTES de post-procesamiento)
    # ===================================================================
    print("\n[5/8] Generando DataFrame de resultados...")
    
    results_df = pd.DataFrame(results)
    print(f"✓ DataFrame creado: {len(results_df)} filas, {len(results_df.columns)} columnas")
    
    # ===================================================================
    # PASO 5.5: Post-procesamiento temporal
    # ===================================================================
    print("\n[5.5/8] Aplicando post-procesamiento temporal...")
    
    original_behaviors = results_df['behavior'].tolist()
    
    # Aplicar pipeline de post-procesamiento
    corrected_behaviors = post_process_pipeline(
        original_behaviors,
        features_df=results_df,
        enable_smoothing=False,  # DESACTIVADO - empeora resultados
        enable_rest_detection=True,  # Solo detectar períodos largos de descanso
        enable_isolated_fix=False  # DESACTIVADO - convierte todo a GRAZING
    )
    
    # Actualizar DataFrame con comportamientos corregidos
    results_df['behavior'] = corrected_behaviors
    
    # Contar cambios
    changes = sum(1 for orig, corr in zip(original_behaviors, corrected_behaviors) if orig != corr)
    change_pct = (changes / len(original_behaviors)) * 100
    print(f"✓ Post-procesamiento completado: {changes} ventanas modificadas ({change_pct:.1f}%)")
    
    # ===================================================================
    # PASO 6: Generar resumen estadístico
    # ===================================================================
    print("\n[6/8] Generando resumen estadístico...")
    
    summary = get_behavior_summary(results_df['behavior'].tolist())
    print_classification_summary(summary)
    
    # Si se usó giroscopio, mostrar comparación
    if use_gyro and behaviors_accel_only:
        behaviors_with_gyro = results_df['behavior'].tolist()
        refinement_stats = get_refinement_statistics(behaviors_accel_only, behaviors_with_gyro)
        print_refinement_summary(refinement_stats)
    
    # ===================================================================
    # PASO 7: Guardar resultados
    # ===================================================================
    if save_results:
        print("\n[7/8] Guardando resultados...")
        
        # Determinar directorio de salida
        if output_dir is None:
            output_dir = config.RESULTS_DIR
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Generar nombre de archivo basado en entrada
        input_name = Path(filepath).stem
        
        # Guardar CSV de resultados
        results_csv = output_path / f"{input_name}_results.csv"
        results_df.to_csv(results_csv, index=False)
        print(f"✓ Resultados guardados: {results_csv}")
        
        # Guardar parámetros de calibración
        if config.SAVE_CALIBRATION:
            calibration_file = output_path / f"{input_name}_calibration.json"
            save_calibration_params(gravity_ref, g_magnitude, intensity_params or {}, str(calibration_file))
        
        # Guardar resumen
        summary_file = output_path / f"{input_name}_summary.txt"
        with open(summary_file, 'w') as f:
            f.write("="*60 + "\n")
            f.write("RESUMEN DE CLASIFICACIÓN\n")
            f.write("="*60 + "\n")
            f.write(f"Archivo: {filepath}\n")
            f.write(f"Total de ventanas: {summary['total']}\n")
            f.write(f"Duración: {summary['duration_seconds']:.1f} seg\n")
            f.write(f"Comportamiento más común: {summary['most_common']}\n\n")
            f.write("Distribución:\n")
            for behavior, count in summary['counts'].items():
                pct = summary['percentages'][behavior]
                f.write(f"  {behavior}: {count} ({pct:.1f}%)\n")
        
        print(f"✓ Resumen guardado: {summary_file}")
    else:
        print("\n[7/7] Saltando guardado de resultados")
    
    print("\n" + "="*70)
    print("✓ PIPELINE COMPLETADO EXITOSAMENTE")
    print("="*70 + "\n")
    
    return results_df, gravity_ref, intensity_params


def process_multiple_files(file_list: list, 
                          use_dynamic_calibration: bool = True,
                          output_dir: str = None) -> Dict[str, pd.DataFrame]:
    """
    Procesa múltiples archivos CSV en batch.
    
    Parámetros:
    -----------
    file_list : list
        Lista de rutas de archivos CSV
    use_dynamic_calibration : bool
        Si True, usa calibración dinámica
    output_dir : str, opcional
        Directorio de salida
    
    Retorna:
    --------
    Dict[str, pd.DataFrame]
        Diccionario {nombre_archivo: results_df}
    
    Ejemplo:
    --------
    >>> files = ['animal_001.csv', 'animal_002.csv']
    >>> all_results = process_multiple_files(files)
    """
    results_dict = {}
    
    print(f"\nProcesando {len(file_list)} archivos en batch...")
    
    for i, filepath in enumerate(file_list, 1):
        print(f"\n{'='*70}")
        print(f"Archivo {i}/{len(file_list)}: {Path(filepath).name}")
        print(f"{'='*70}")
        
        try:
            results_df, _, _ = complete_pipeline(
                filepath,
                use_dynamic_calibration=use_dynamic_calibration,
                save_results=True,
                output_dir=output_dir
            )
            results_dict[Path(filepath).stem] = results_df
            print(f"✓ Completado: {Path(filepath).name}")
        except Exception as e:
            print(f"✗ Error procesando {filepath}: {e}")
            continue
    
    print(f"\n{'='*70}")
    print(f"Procesamiento batch completado: {len(results_dict)}/{len(file_list)} exitosos")
    print(f"{'='*70}\n")
    
    return results_dict
