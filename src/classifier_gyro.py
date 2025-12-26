"""
Módulo de Clasificación con Giroscopio
======================================

Extiende classifier.py usando datos del giroscopio para refinar clasificaciones.
Reutiliza classify_relative() como base y mejora con información de rotación.
"""

from typing import Dict, Tuple
import numpy as np

# Importar funciones del clasificador base
from .classifier import classify_relative, classify_absolute, get_behavior_summary, print_classification_summary
from . import config_gyro as config


def compute_gyro_confidence(features: Dict[str, float], 
                           behavior: str) -> float:
    """
    Calcula la confianza de una clasificación basada en features del giroscopio.
    
    Evalúa qué tan bien los datos de rotación coinciden con el comportamiento.
    
    Parámetros:
    -----------
    features : Dict[str, float]
        Features que incluyen datos de giroscopio
    behavior : str
        Comportamiento propuesto
    
    Retorna:
    --------
    float
        Confianza de 0.0 (baja) a 1.0 (alta)
    """
    gyro_mean = features.get('gyro_mean', 0)
    gyro_var = features.get('gyro_var_total', 0)
    gyro_ratio = features.get('gyro_rotation_ratio', 0)
    has_rhythm = features.get('gyro_has_rhythm', False)
    peak_freq = features.get('gyro_peak_freq', 0)
    
    confidence = 0.5  # Confianza base
    
    if behavior == config.BEHAVIOR_RESTING:
        # Reposo: rotación muy baja
        if gyro_mean < config.GYRO_RESTING_MAX:
            confidence = 1.0 - (gyro_mean / config.GYRO_RESTING_MAX)
        else:
            confidence = 0.0
    
    elif behavior == config.BEHAVIOR_RUMINATING:
        # Rumia: CLAVE es detectar patrón rítmico de masticación
        if has_rhythm and config.GYRO_RUMINATING_FREQ_MIN < peak_freq < config.GYRO_RUMINATING_FREQ_MAX:
            # Ritmo claro en rango de masticación → ALTA confianza
            confidence = 0.98
        elif (config.GYRO_RUMINATING_MIN < gyro_mean < config.GYRO_RUMINATING_MAX and
              config.GYRO_RUMINATING_VARIANCE_MIN < gyro_var < config.GYRO_RUMINATING_VARIANCE_MAX):
            # Parámetros correctos pero sin ritmo claro → confianza moderada
            confidence = 0.7
        else:
            confidence = 0.2
    
    elif behavior == config.BEHAVIOR_GRAZING:
        # Pastoreo: rotación vertical dominante
        if (gyro_mean > config.GYRO_GRAZING_VERTICAL_MIN and
            gyro_ratio > config.GYRO_GRAZING_PATTERN_RATIO):
            confidence = 0.9
        else:
            confidence = 0.5
    
    elif behavior == config.BEHAVIOR_WALKING:
        # Caminata: rotación alta con ritmo
        if gyro_mean > config.GYRO_WALKING_MIN:
            confidence = 0.7
            # Bonus si tiene ritmo en rango de paso
            if has_rhythm and config.GYRO_WALKING_FREQ_MIN < peak_freq < config.GYRO_WALKING_FREQ_MAX:
                confidence = 0.9
        else:
            confidence = 0.4
    
    else:  # OTHER
        confidence = 0.5
    
    return np.clip(confidence, 0.0, 1.0)


def refine_with_gyro(accel_behavior: str, 
                    features: Dict[str, float],
                    gyro_intensity_params: Dict[str, float] = None) -> str:
    """
    Refina la clasificación del acelerómetro usando datos del giroscopio.
    
    Estrategia:
    1. Si acelerómetro es seguro → validar con gyro, cambiar solo si hay contradicción clara
    2. Si acelerómetro dice OTHER → intentar clasificar con gyro
    3. RUMINATING solo puede detectarse con gyro (patrón de masticación)
    
    Si gyro_intensity_params está disponible, usa umbrales RELATIVOS (adaptados al collar).
    Si no, usa umbrales ABSOLUTOS de config_gyro.
    
    Parámetros:
    -----------
    accel_behavior : str
        Comportamiento clasificado por acelerómetro solo
    features : Dict[str, float]
        Features completos (accel + gyro)
    gyro_intensity_params : Dict[str, float], opcional
        Parámetros de calibración dinámica del giroscopio
    
    Retorna:
    --------
    str
        Comportamiento refinado
    """
    gyro_mean = features.get('gyro_mean', 0)
    gyro_var = features.get('gyro_var_total', 0)
    gyro_ratio = features.get('gyro_rotation_ratio', 0)
    has_rhythm = features.get('gyro_has_rhythm', False)
    peak_freq = features.get('gyro_peak_freq', 0)
    rotation_vertical_mean = features.get('gyro_rotation_vertical_mean', 0)
    
    # Determinar umbrales (relativos si hay calibración, absolutos si no)
    if gyro_intensity_params is not None:
        # UMBRALES RELATIVOS (adaptados al collar)
        baseline = gyro_intensity_params['baseline_rotation']
        resting_var_max = gyro_intensity_params['resting_var'] * 2.0
        
        # Rangos relativos para cada comportamiento
        resting_max = baseline * 1.5
        ruminating_min = baseline * 0.8
        ruminating_max = baseline * 3.5
        grazing_min = baseline * 1.2
        walking_min = baseline * 2.0
        
        # Varianzas relativas
        ruminating_var_min = gyro_intensity_params['ruminating_rotation_var'] * 0.5
        ruminating_var_max = gyro_intensity_params['ruminating_rotation_var'] * 3.0
    else:
        # UMBRALES ABSOLUTOS (fallback si no hay calibración)
        resting_max = config.GYRO_RESTING_MAX
        resting_var_max = config.GYRO_RESTING_VARIANCE_MAX
        ruminating_min = config.GYRO_RUMINATING_MIN
        ruminating_max = config.GYRO_RUMINATING_MAX
        ruminating_var_min = config.GYRO_RUMINATING_VARIANCE_MIN
        ruminating_var_max = config.GYRO_RUMINATING_VARIANCE_MAX
        grazing_min = config.GYRO_GRAZING_VERTICAL_MIN
        walking_min = config.GYRO_WALKING_MIN
    
    # CASO 1: Acelerómetro dice RESTING
    # PRIORIDAD AL ACELERÓMETRO: Si detectó quietud (varianza muy baja), mantener RESTING
    # El giroscopio solo puede detectar RUMINATING si hay ritmo MUY claro
    if accel_behavior == config.BEHAVIOR_RESTING:
        if config.GYRO_CAN_VALIDATE_RESTING:
            # Solo cambiar a RUMINATING si hay ritmo MUY claro Y rotación moderada
            # (el animal está quieto pero masticando)
            if has_rhythm and config.GYRO_RUMINATING_FREQ_MIN < peak_freq < config.GYRO_RUMINATING_FREQ_MAX:
                if (ruminating_min < gyro_mean < ruminating_max and
                    ruminating_var_min < gyro_var < ruminating_var_max):
                    # Ritmo confirmado + rotación en rango correcto → RUMINATING
                    return config.BEHAVIOR_RUMINATING
            
            # En cualquier otro caso: SI EL ACELERÓMETRO DICE QUIETO, ES QUIETO
            # Ignorar rotaciones de cabeza sin ritmo claro
            return config.BEHAVIOR_RESTING
        return config.BEHAVIOR_RESTING
    
    # CASO 2: Acelerómetro dice RUMINATING
    # El acelerómetro tiene dificultad para detectar rumia, validar con gyro
    elif accel_behavior == config.BEHAVIOR_RUMINATING:
        # Validar con patrón de masticación
        if (ruminating_min < gyro_mean < ruminating_max and
            ruminating_var_min < gyro_var < ruminating_var_max):
            # Gyro confirma rumia
            return config.BEHAVIOR_RUMINATING
        else:
            # Gyro no confirma, probablemente sea RESTING u OTHER
            if gyro_mean < resting_max:
                return config.BEHAVIOR_RESTING
            else:
                return config.BEHAVIOR_OTHER
    
    # CASO 3: Acelerómetro dice GRAZING
    elif accel_behavior == config.BEHAVIOR_GRAZING:
        if config.GYRO_CAN_VALIDATE_GRAZING:
            # Primero verificar si podría ser RUMINATING (prioridad)
            if has_rhythm and config.GYRO_RUMINATING_FREQ_MIN < peak_freq < config.GYRO_RUMINATING_FREQ_MAX:
                if (ruminating_min < gyro_mean < ruminating_max and
                    ruminating_var_min < gyro_var < ruminating_var_max):
                    return config.BEHAVIOR_RUMINATING
            
            # Validar patrón vertical de pastoreo (MUY estricto)
            if rotation_vertical_mean > grazing_min * 1.1:  # Aumentado de 0.9 - MUY estricto
                # Gyro confirma pastoreo con movimiento claro
                return config.BEHAVIOR_GRAZING
            else:
                # Si rotación es baja, revisar si es RESTING (animal quieto)
                # PRIORIDAD: Si acelerómetro dice GRAZING pero gyro muestra poca rotación → probablemente RESTING
                if gyro_mean < resting_max * 1.3:
                    return config.BEHAVIOR_RESTING
                # Si tiene patrón de rumia
                elif (ruminating_min < gyro_mean < ruminating_max and
                      ruminating_var_min < gyro_var < ruminating_var_max):
                    return config.BEHAVIOR_RUMINATING
                # Si no, mantener GRAZING
                return config.BEHAVIOR_GRAZING
        return config.BEHAVIOR_GRAZING
    
    # CASO 4: Acelerómetro dice WALKING
    elif accel_behavior == config.BEHAVIOR_WALKING:
        if config.GYRO_CAN_VALIDATE_WALKING:
            # Validar con rotación alta (más permisivo)
            if gyro_mean > walking_min * 0.6:  # Menos restrictivo
                return config.BEHAVIOR_WALKING
            # Si rotación es baja, podría ser otro comportamiento
            if gyro_mean < resting_max:
                return config.BEHAVIOR_RESTING
            # Mantener WALKING si no hay evidencia fuerte contra
            return config.BEHAVIOR_WALKING
        return config.BEHAVIOR_WALKING
    
    # CASO 5: Acelerómetro dice OTHER
    # Intentar clasificar usando gyro
    elif accel_behavior == config.BEHAVIOR_OTHER:
        # Prioridad 1: Detectar RUMINATING (solo gyro puede hacerlo bien)
        if config.GYRO_CAN_DETECT_RUMINATING:
            # Opción A: Ritmo claro en rango de masticación → ALTA confianza
            if has_rhythm and config.GYRO_RUMINATING_FREQ_MIN < peak_freq < config.GYRO_RUMINATING_FREQ_MAX:
                if gyro_intensity_params is not None:
                    baseline = gyro_intensity_params['baseline_rotation']
                    if gyro_mean > baseline * 0.8:  # Cualquier rotación con ritmo
                        return config.BEHAVIOR_RUMINATING
                else:
                    return config.BEHAVIOR_RUMINATING
            
            # Opción B: Rotación moderada con varianza característica
            if (ruminating_min < gyro_mean < ruminating_max and
                ruminating_var_min < gyro_var < ruminating_var_max):
                return config.BEHAVIOR_RUMINATING
        
        # Prioridad 2: Detectar WALKING con ritmo
        if config.GYRO_CAN_VALIDATE_WALKING:
            if gyro_mean > walking_min and has_rhythm:
                if config.GYRO_WALKING_FREQ_MIN < peak_freq < config.GYRO_WALKING_FREQ_MAX:
                    return config.BEHAVIOR_WALKING
        
        # Prioridad 3: Detectar GRAZING con patrón vertical (MUY estricto)
        if config.GYRO_CAN_VALIDATE_GRAZING:
            if rotation_vertical_mean > grazing_min * 1.2:  # Aumentado de 1.0 - requiere rotación clara
                return config.BEHAVIOR_GRAZING
        
        # Si gyro tampoco puede clasificar claramente, verificar si es RESTING
        # (animal quieto que acelerómetro no pudo determinar)
        if gyro_mean < resting_max * 1.2 and gyro_var < ruminating_var_min:
            return config.BEHAVIOR_RESTING
        
        # Si gyro tampoco puede clasificar, mantener OTHER
        return config.BEHAVIOR_OTHER
    
    # Default: mantener clasificación original
    return accel_behavior


def classify_with_gyro(features: Dict[str, float], 
                      use_relative: bool = True,
                      gyro_intensity_params: Dict[str, float] = None) -> str:
    """
    Clasifica comportamiento usando acelerómetro + giroscopio.
    
    Proceso:
    1. Clasificar con acelerómetro (reutilizar código base)
    2. Refinar con giroscopio (usando calibración si está disponible)
    3. Retornar clasificación mejorada
    
    Parámetros:
    -----------
    features : Dict[str, float]
        Features completos de compute_window_features_with_gyro()
        Debe incluir features de acelerómetro Y giroscopio
    use_relative : bool
        True para usar umbrales relativos del acelerómetro
    gyro_intensity_params : Dict[str, float], opcional
        Parámetros de calibración dinámica del giroscopio
    
    Retorna:
    --------
    str
        Comportamiento clasificado
    
    Ejemplo:
    --------
    >>> features = compute_window_features_with_gyro(accel, gyro, gravity, g_mag, bias, gyro_params)
    >>> behavior = classify_with_gyro(features, gyro_intensity_params=gyro_params)
    >>> print(behavior)
    RUMINATING
    """
    # Paso 1: Clasificar con acelerómetro (base)
    if use_relative:
        accel_behavior = classify_relative(features)
    else:
        accel_behavior = classify_absolute(features)
    
    # Paso 2: Refinar con giroscopio (pasar parámetros de calibración)
    final_behavior = refine_with_gyro(accel_behavior, features, gyro_intensity_params)
    
    return final_behavior


def classify_with_gyro_and_confidence(features: Dict[str, float],
                                     use_relative: bool = True,
                                     gyro_intensity_params: Dict[str, float] = None) -> Tuple[str, float, str]:
    """
    Clasifica con gyro y retorna confianza + clasificación base del acelerómetro.
    
    Útil para análisis y debugging: permite ver qué decidió el acelerómetro
    y cómo el giroscopio modificó la decisión.
    
    Parámetros:
    -----------
    features : Dict[str, float]
        Features completos (accel + gyro)
    use_relative : bool
        True para usar umbrales relativos
    gyro_intensity_params : Dict[str, float], opcional
        Parámetros de calibración dinámica del giroscopio
    
    Retorna:
    --------
    Tuple[str, float, str]
        (comportamiento_final, confianza, comportamiento_accel)
    
    Ejemplo:
    --------
    >>> final, conf, accel = classify_with_gyro_and_confidence(features, gyro_params=params)
    >>> if final != accel:
    >>>     print(f"Gyro cambió clasificación: {accel} → {final} (conf: {conf:.2f})")
    """
    # Clasificar con acelerómetro
    if use_relative:
        accel_behavior = classify_relative(features)
    else:
        accel_behavior = classify_absolute(features)
    
    # Refinar con giroscopio (pasar parámetros de calibración)
    final_behavior = refine_with_gyro(accel_behavior, features, gyro_intensity_params)
    
    # Calcular confianza
    confidence = compute_gyro_confidence(features, final_behavior)
    
    return final_behavior, confidence, accel_behavior


def get_refinement_statistics(behaviors_accel: list, 
                             behaviors_gyro: list) -> Dict[str, any]:
    """
    Compara clasificaciones con/sin giroscopio para análisis.
    
    Útil para validar cuánto ayuda el giroscopio.
    
    Parámetros:
    -----------
    behaviors_accel : list
        Lista de comportamientos clasificados solo con acelerómetro
    behaviors_gyro : list
        Lista de comportamientos clasificados con accel + gyro
    
    Retorna:
    --------
    Dict[str, any]
        Estadísticas de refinamiento:
        - total_changes: Cuántas ventanas cambiaron
        - percent_changed: Porcentaje de ventanas modificadas
        - changes_by_type: Dict con tipos de cambios (ej: OTHER → RUMINATING)
        - summary_accel: Resumen de clasificación solo accel
        - summary_gyro: Resumen de clasificación con gyro
    
    Ejemplo:
    --------
    >>> stats = get_refinement_statistics(accel_only, with_gyro)
    >>> print(f"Gyro modificó {stats['percent_changed']:.1f}% de las ventanas")
    >>> print(f"OTHER → RUMINATING: {stats['changes_by_type'].get('OTHER→RUMINATING', 0)}")
    """
    changes = {}
    total_changes = 0
    
    for accel, gyro in zip(behaviors_accel, behaviors_gyro):
        if accel != gyro:
            total_changes += 1
            change_key = f"{accel}→{gyro}"
            changes[change_key] = changes.get(change_key, 0) + 1
    
    percent_changed = (total_changes / len(behaviors_accel) * 100) if behaviors_accel else 0
    
    summary_accel = get_behavior_summary(behaviors_accel)
    summary_gyro = get_behavior_summary(behaviors_gyro)
    
    return {
        'total_changes': total_changes,
        'percent_changed': percent_changed,
        'changes_by_type': changes,
        'summary_accel': summary_accel,
        'summary_gyro': summary_gyro
    }


def print_refinement_summary(stats: Dict[str, any]) -> None:
    """
    Imprime resumen legible de cómo el giroscopio refinó las clasificaciones.
    
    Parámetros:
    -----------
    stats : Dict[str, any]
        Diccionario retornado por get_refinement_statistics()
    """
    print("\n" + "="*70)
    print("RESUMEN DE REFINAMIENTO CON GIROSCOPIO")
    print("="*70)
    print(f"Total de ventanas modificadas: {stats['total_changes']} ({stats['percent_changed']:.1f}%)")
    print("\nTipos de cambios:")
    print("-" * 70)
    
    for change_type, count in sorted(stats['changes_by_type'].items(), key=lambda x: -x[1]):
        pct = count / stats['summary_accel']['total'] * 100
        print(f"  {change_type:30s}: {count:5d} ventanas ({pct:5.1f}%)")
    
    print("\n" + "="*70)
    print("COMPARACIÓN: SIN GYRO vs CON GYRO")
    print("="*70)
    
    print("\n--- Solo Acelerómetro ---")
    for behavior in config.ALL_BEHAVIORS:
        count_accel = stats['summary_accel']['counts'].get(behavior, 0)
        pct_accel = stats['summary_accel']['percentages'].get(behavior, 0)
        print(f"  {behavior:15s}: {count_accel:5d} ({pct_accel:5.1f}%)")
    
    print("\n--- Con Giroscopio ---")
    for behavior in config.ALL_BEHAVIORS:
        count_gyro = stats['summary_gyro']['counts'].get(behavior, 0)
        pct_gyro = stats['summary_gyro']['percentages'].get(behavior, 0)
        diff = count_gyro - stats['summary_accel']['counts'].get(behavior, 0)
        sign = "+" if diff > 0 else ""
        print(f"  {behavior:15s}: {count_gyro:5d} ({pct_gyro:5.1f}%) [{sign}{diff}]")
    
    print("="*70 + "\n")
