"""
Módulo de Clasificación de Comportamientos
==========================================

Implementa dos estrategias de clasificación:
- Estrategia A: Umbrales absolutos (sin calibración dinámica)
- Estrategia B: Umbrales relativos (CON calibración dinámica - RECOMENDADO)
"""

from typing import Dict
from . import config


def classify_absolute(features: Dict[str, float]) -> str:
    """
    ESTRATEGIA A: Clasificación usando umbrales absolutos en unidades físicas.
    
    Usa valores fijos independientes del animal o configuración del collar.
    Menos robusto pero útil cuando no hay calibración dinámica disponible.
    
    Parámetros:
    -----------
    features : Dict[str, float]
        Diccionario de features de compute_window_features
        Debe contener: var_total, var_vertical, var_horizontal, 
                      mean_total, ratio_vert_horiz
    
    Retorna:
    --------
    str
        Comportamiento clasificado: 'RESTING', 'RUMINATING', 'GRAZING', 
                                    'WALKING', o 'OTHER'
    
    Lógica de Clasificación:
    ------------------------
    1. RESTING (Descanso/Hechada):
       - Casi sin movimiento
       - Varianza total muy baja
       - Magnitud promedio muy baja
       
    2. RUMINATING (Rumia):
       - Baja actividad con movimientos pequeños y rítmicos
       - Preferencia por componente vertical (mandíbula)
       - Varianza total baja-moderada
       
    3. GRAZING (Pastoreo/Comer):
       - Movimientos verticales dominantes de intensidad media-alta
       - Cabeza sube y baja para arrancar/morder pasto
       - Alto ratio vertical/horizontal
       
    4. WALKING (Caminata):
       - Alta actividad total
       - Predominio de movimiento horizontal
       - Desplazamiento del cuerpo
       
    5. OTHER:
       - No encaja claramente en ninguna categoría anterior
    
    Ejemplo:
    --------
    >>> features = compute_window_features(components)
    >>> behavior = classify_absolute(features)
    >>> print(f"Comportamiento: {behavior}")
    """
    
    var_total = features['var_total']
    var_vert = features['var_vertical']
    var_horiz = features['var_horizontal']
    mean_total = features['mean_total']
    ratio_vert_horiz = features['ratio_vert_horiz']
    
    # REGLA 1: DESCANSO - Casi sin movimiento
    if (var_total < config.THRESHOLD_RESTING_VAR and 
        mean_total < config.THRESHOLD_RESTING_MEAN):
        return config.BEHAVIOR_RESTING
    
    # REGLA 2: RUMIA - Baja actividad con ligera preferencia vertical
    # Los movimientos de la mandíbula son principalmente verticales pero pequeños
    if (config.THRESHOLD_RUMINATING_VAR_MIN < var_total < config.THRESHOLD_RUMINATING_VAR_MAX and 
        ratio_vert_horiz > config.THRESHOLD_RUMINATING_RATIO):
        return config.BEHAVIOR_RUMINATING
    
    # REGLA 3: PASTOREO - Movimientos verticales dominantes de intensidad media-alta
    # La cabeza sube y baja para arrancar y masticar pasto
    if (var_vert > config.THRESHOLD_GRAZING_VAR_VERT and 
        ratio_vert_horiz > config.THRESHOLD_GRAZING_RATIO and 
        config.THRESHOLD_GRAZING_MEAN_MIN < mean_total < config.THRESHOLD_GRAZING_MEAN_MAX):
        return config.BEHAVIOR_GRAZING
    
    # REGLA 4: CAMINATA - Alta actividad con predominio horizontal
    # El movimiento del cuerpo es principalmente en el plano horizontal
    if var_total > config.THRESHOLD_WALKING_VAR and var_horiz > var_vert:
        return config.BEHAVIOR_WALKING
    
    # DEFAULT: No encaja claramente en ninguna categoría
    return config.BEHAVIOR_OTHER


def classify_relative(features: Dict[str, float]) -> str:
    """
    ESTRATEGIA B: Clasificación usando umbrales relativos normalizados.
    
    ⭐ ESTRATEGIA RECOMENDADA ⭐
    
    Usa valores normalizados respecto a la calibración dinámica del animal.
    Mucho más robusto entre diferentes animales y configuraciones de collar.
    Requiere haber ejecutado calibrate_intensity() primero.
    
    Parámetros:
    -----------
    features : Dict[str, float]
        Diccionario de features de compute_window_features CON intensity_params.
        Debe contener: var_total_normalized, ratio_vert_horiz, 
                      ratio_vs_grazing, ratio_vs_walking, mean_total
    
    Retorna:
    --------
    str
        Comportamiento clasificado: 'RESTING', 'RUMINATING', 'GRAZING', 
                                    'WALKING', o 'OTHER'
    
    Lógica de Clasificación:
    ------------------------
    Los umbrales son relativos a los valores de calibración:
    
    1. RESTING (Descanso):
       - Varianza < 1.5× baseline
       - Movimiento menor que el reposo típico
       
    2. RUMINATING (Rumia):
       - Varianza 1.5-3× baseline
       - Actividad moderada con predominio vertical
       
    3. GRAZING (Pastoreo):
       - Varianza similar a referencia de pastoreo (0.7-1.5×)
       - Clara dominancia vertical (ratio > 1.2)
       
    4. WALKING (Caminata):
       - Varianza alta (≥0.6× referencia de caminata)
       - Predominio horizontal (ratio < 0.9)
    
    Ventajas sobre classify_absolute:
    ---------------------------------
    - Se adapta automáticamente a cada animal
    - Compensa diferencias en montaje del collar
    - Compensa diferencias en tamaño/raza del animal
    - Más robusto a variaciones en ganancia del sensor
    
    Ejemplo:
    --------
    >>> # Después de calibración dinámica
    >>> components = decompose_accelerations(window, gravity_ref, g_mag)
    >>> features = compute_window_features(components, intensity_params)
    >>> behavior = classify_relative(features)
    >>> print(f"Comportamiento: {behavior}")
    """
    
    # Verificar que tenemos features normalizadas
    if 'var_total_normalized' not in features:
        raise ValueError(
            "classify_relative requiere features normalizadas. "
            "Asegúrate de pasar intensity_params a compute_window_features()."
        )
    
    var_norm = features['var_total_normalized']
    ratio_vert_horiz = features['ratio_vert_horiz']
    ratio_grazing = features['ratio_vs_grazing']
    ratio_walking = features['ratio_vs_walking']
    
    # REGLA 1: DESCANSO - Varianza menor al baseline típico
    if var_norm < config.RELATIVE_RESTING_FACTOR:
        return config.BEHAVIOR_RESTING
    
    # REGLA 2: RUMIA - Actividad moderada con predominio vertical
    # Entre 1.5× y 3× el baseline, con movimientos principalmente verticales
    if (config.RELATIVE_RUMINATING_MIN < var_norm < config.RELATIVE_RUMINATING_MAX and 
        ratio_vert_horiz > config.RELATIVE_RUMINATING_RATIO):
        return config.BEHAVIOR_RUMINATING
    
    # REGLA 3: PASTOREO - Similar a referencia de pastoreo
    # Varianza comparable al pastoreo típico con clara dominancia vertical
    if (config.RELATIVE_GRAZING_MIN < ratio_grazing < config.RELATIVE_GRAZING_MAX and 
        ratio_vert_horiz > config.RELATIVE_GRAZING_RATIO):
        return config.BEHAVIOR_GRAZING
    
    # REGLA 4: CAMINATA - Alta actividad con predominio horizontal
    # Varianza alta (cercana a caminata) con movimiento principalmente horizontal
    if (ratio_walking > config.RELATIVE_WALKING_FACTOR and 
        ratio_vert_horiz < config.RELATIVE_WALKING_RATIO):
        return config.BEHAVIOR_WALKING
    
    # DEFAULT: No encaja claramente en ninguna categoría
    return config.BEHAVIOR_OTHER


def classify_with_confidence(features: Dict[str, float], 
                            use_relative: bool = True) -> tuple[str, float]:
    """
    Clasifica comportamiento y calcula un score de confianza.
    
    El score de confianza indica qué tan "cerca" está la ventana del
    centro de su categoría clasificada.
    
    Parámetros:
    -----------
    features : Dict[str, float]
        Features de la ventana
    use_relative : bool
        True para usar umbrales relativos, False para absolutos
    
    Retorna:
    --------
    tuple[str, float]
        (comportamiento, confianza)
        confianza es un valor entre 0 y 1:
        - 1.0: muy seguro de la clasificación
        - 0.5: medianamente seguro
        - 0.0: muy inseguro (cerca de límites)
    
    Ejemplo:
    --------
    >>> behavior, confidence = classify_with_confidence(features)
    >>> print(f"{behavior} (confianza: {confidence:.2f})")
    GRAZING (confianza: 0.85)
    """
    # Clasificar normalmente
    if use_relative:
        behavior = classify_relative(features)
    else:
        behavior = classify_absolute(features)
    
    # Calcular confianza basada en qué tan lejos está de los límites
    # Por simplicidad, usamos la distancia normalizada de los umbrales
    # TODO: Implementar cálculo de confianza más sofisticado
    
    # Por ahora retornamos confianza constante
    # En una implementación completa, esto calcularía distancias a umbrales
    confidence = 0.75  # Placeholder
    
    return behavior, confidence


def get_behavior_summary(behaviors: list) -> Dict[str, any]:
    """
    Genera un resumen estadístico de una lista de comportamientos.
    
    Parámetros:
    -----------
    behaviors : list
        Lista de comportamientos clasificados (strings)
    
    Retorna:
    --------
    Dict[str, any]
        Resumen con:
        - counts: Diccionario con conteo por comportamiento
        - percentages: Diccionario con porcentaje por comportamiento
        - total: Total de ventanas
        - duration_seconds: Duración total en segundos
        - most_common: Comportamiento más común
    
    Ejemplo:
    --------
    >>> behaviors = ['RESTING', 'RESTING', 'GRAZING', 'WALKING', 'GRAZING']
    >>> summary = get_behavior_summary(behaviors)
    >>> print(summary['most_common'])
    RESTING
    """
    import numpy as np
    
    total = len(behaviors)
    unique, counts = np.unique(behaviors, return_counts=True)
    
    counts_dict = dict(zip(unique, counts.tolist()))
    percentages_dict = {b: (c / total * 100) for b, c in counts_dict.items()}
    
    # Comportamiento más común
    most_common_idx = np.argmax(counts)
    most_common = unique[most_common_idx]
    
    # Duración (asumiendo window_size y sample_rate de config)
    window_duration = config.WINDOW_SIZE / config.SAMPLE_RATE
    total_duration = total * window_duration
    
    summary = {
        'counts': counts_dict,
        'percentages': percentages_dict,
        'total': total,
        'duration_seconds': total_duration,
        'most_common': most_common
    }
    
    return summary


def print_classification_summary(summary: Dict[str, any]) -> None:
    """
    Imprime un resumen legible de clasificaciones.
    
    Parámetros:
    -----------
    summary : Dict[str, any]
        Diccionario retornado por get_behavior_summary()
    """
    print("\n" + "="*60)
    print("RESUMEN DE CLASIFICACIÓN")
    print("="*60)
    print(f"Total de ventanas: {summary['total']}")
    print(f"Duración total: {summary['duration_seconds']:.1f} segundos ({summary['duration_seconds']/60:.1f} min)")
    print(f"\nComportamiento más común: {summary['most_common']}")
    print("\nDistribución de comportamientos:")
    print("-" * 60)
    
    for behavior in config.ALL_BEHAVIORS:
        if behavior in summary['counts']:
            count = summary['counts'][behavior]
            pct = summary['percentages'][behavior]
            duration = count * (config.WINDOW_SIZE / config.SAMPLE_RATE)
            print(f"  {behavior:15s}: {count:5d} ventanas ({pct:5.1f}%) - {duration:6.1f} seg")
        else:
            print(f"  {behavior:15s}: {0:5d} ventanas ({0:5.1f}%) - {0:6.1f} seg")
    
    print("="*60 + "\n")
