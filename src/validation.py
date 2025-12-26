"""
Módulo de Validación y Ajuste de Umbrales
=========================================

Herramientas para comparar clasificaciones automáticas con anotaciones manuales
y ajustar umbrales del clasificador.
"""

import numpy as np
import pandas as pd
from typing import Dict, List
from sklearn.metrics import confusion_matrix, classification_report, accuracy_score, f1_score

from . import config


def interactive_threshold_tuning(results_df: pd.DataFrame, 
                                video_annotations: Dict[float, str]) -> pd.DataFrame:
    """
    Herramienta para ajustar umbrales comparando con anotaciones de video.
    
    Compara las clasificaciones automáticas con anotaciones manuales (ground truth)
    y genera métricas de evaluación detalladas.
    
    Parámetros:
    -----------
    results_df : pd.DataFrame
        DataFrame con clasificaciones automáticas (de complete_pipeline)
        Debe tener columnas: 'timestamp', 'behavior', y features
    video_annotations : Dict[float, str]
        Diccionario con {timestamp: comportamiento_real}
        Timestamps deben ser comparables con results_df['timestamp']
        Comportamientos deben ser uno de: config.ALL_BEHAVIORS
    
    Retorna:
    --------
    pd.DataFrame
        DataFrame alineado con columnas:
        - timestamp: Timestamp de la ventana
        - true: Comportamiento real (del video)
        - predicted: Comportamiento predicho (automático)
        - correct: Boolean indicando si la clasificación fue correcta
        - features: Todas las features de la ventana
    
    Imprime:
    --------
    - Matriz de confusión
    - Reporte de clasificación (precision, recall, F1)
    - Análisis de errores por clase
    - Features típicas de errores
    
    Ejemplo:
    --------
    >>> # Crear anotaciones del video
    >>> annotations = {
    ...     0.0: 'RESTING',
    ...     10.5: 'GRAZING',
    ...     25.3: 'WALKING',
    ...     # ...
    ... }
    >>> aligned_df = interactive_threshold_tuning(results_df, annotations)
    >>> print(f"Accuracy: {aligned_df['correct'].mean():.2%}")
    """
    
    print("\n" + "="*70)
    print("VALIDACIÓN CON ANOTACIONES MANUALES")
    print("="*70)
    print(f"Clasificaciones automáticas: {len(results_df)}")
    print(f"Anotaciones manuales: {len(video_annotations)}")
    
    # Alinear clasificaciones con anotaciones del video
    aligned = []
    
    for ts, true_behavior in video_annotations.items():
        # Encontrar ventana más cercana en tiempo
        time_diffs = np.abs(results_df['timestamp'].astype(float) - float(ts))
        idx = time_diffs.idxmin()
        
        predicted = results_df.loc[idx, 'behavior']
        features_dict = results_df.loc[idx].to_dict()
        
        aligned.append({
            'timestamp': ts,
            'true': true_behavior,
            'predicted': predicted,
            'correct': true_behavior == predicted,
            **features_dict
        })
    
    aligned_df = pd.DataFrame(aligned)
    
    # Extraer listas para sklearn
    y_true = aligned_df['true']
    y_pred = aligned_df['predicted']
    
    # ===================================================================
    # Métricas Globales
    # ===================================================================
    print("\n" + "-"*70)
    print("MÉTRICAS GLOBALES")
    print("-"*70)
    
    accuracy = accuracy_score(y_true, y_pred)
    f1_macro = f1_score(y_true, y_pred, average='macro')
    f1_weighted = f1_score(y_true, y_pred, average='weighted')
    
    print(f"Accuracy (exactitud): {accuracy:.2%}")
    print(f"F1-Score (macro): {f1_macro:.3f}")
    print(f"F1-Score (weighted): {f1_weighted:.3f}")
    print(f"Clasificaciones correctas: {aligned_df['correct'].sum()}/{len(aligned_df)}")
    
    # ===================================================================
    # Matriz de Confusión
    # ===================================================================
    print("\n" + "-"*70)
    print("MATRIZ DE CONFUSIÓN")
    print("-"*70)
    print("(Filas=Verdadero, Columnas=Predicho)\n")
    
    # Obtener labels únicos presentes
    labels_present = sorted(set(y_true) | set(y_pred))
    
    cm = confusion_matrix(y_true, y_pred, labels=labels_present)
    
    # Imprimir header
    print("            ", end="")
    for label in labels_present:
        print(f"{label:12s}", end="")
    print()
    print("-" * (12 + 12 * len(labels_present)))
    
    # Imprimir filas
    for i, true_label in enumerate(labels_present):
        print(f"{true_label:12s}", end="")
        for j, pred_label in enumerate(labels_present):
            print(f"{cm[i, j]:12d}", end="")
        print()
    
    # ===================================================================
    # Reporte de Clasificación
    # ===================================================================
    print("\n" + "-"*70)
    print("REPORTE DE CLASIFICACIÓN DETALLADO")
    print("-"*70)
    print(classification_report(y_true, y_pred, labels=labels_present))
    
    # ===================================================================
    # Análisis de Errores
    # ===================================================================
    print("-"*70)
    print("ANÁLISIS DE ERRORES")
    print("-"*70)
    
    errors = aligned_df[~aligned_df['correct']]
    print(f"\nErrores encontrados: {len(errors)} de {len(aligned_df)} ({len(errors)/len(aligned_df):.1%})")
    
    if len(errors) > 0:
        print("\nConfusiones más comunes:")
        print("-" * 70)
        
        for true_class in labels_present:
            confused = errors[errors['true'] == true_class]
            
            if len(confused) > 0:
                print(f"\n{true_class} confundido con:")
                confusion_counts = confused['predicted'].value_counts()
                for pred_class, count in confusion_counts.items():
                    pct = count / len(confused) * 100
                    print(f"  {pred_class:15s}: {count:3d} veces ({pct:5.1f}%)")
                
                # Mostrar features típicas de estos errores
                print(f"\n  Features típicas cuando {true_class} se confunde:")
                feature_cols = ['var_total', 'var_vertical', 'var_horizontal', 
                              'mean_total', 'ratio_vert_horiz']
                
                # Filtrar solo las features que existen
                available_features = [f for f in feature_cols if f in confused.columns]
                
                if available_features:
                    stats = confused[available_features].describe().loc[['mean', '50%', 'std']]
                    print(stats.to_string())
    
    # ===================================================================
    # Sugerencias de Ajuste
    # ===================================================================
    print("\n" + "-"*70)
    print("SUGERENCIAS DE AJUSTE")
    print("-"*70)
    
    if accuracy < 0.7:
        print("\n⚠️  Accuracy bajo (<70%). Sugerencias:")
        print("  - Verificar que el collar esté bien montado")
        print("  - Revisar si las anotaciones están bien alineadas temporalmente")
        print("  - Considerar ajustar umbrales en config.py")
        print("  - Verificar que la calibración se hizo con animal quieto")
    elif accuracy < 0.85:
        print("\n⚡ Accuracy moderado (70-85%). Sugerencias:")
        print("  - Ajustar umbrales específicos de las clases con más errores")
        print("  - Considerar agregar post-procesamiento temporal")
    else:
        print("\n✓ Accuracy bueno (>85%). El algoritmo funciona bien.")
    
    # Identificar clase más problemática
    if len(errors) > 0:
        most_confused = errors['true'].value_counts().idxmax()
        worst_accuracy = 1 - (len(errors[errors['true'] == most_confused]) / 
                             len(aligned_df[aligned_df['true'] == most_confused]))
        
        print(f"\nClase más problemática: {most_confused} (accuracy: {worst_accuracy:.1%})")
        print(f"  Revisar umbrales de {most_confused} en config.py")
    
    print("="*70 + "\n")
    
    return aligned_df


def create_sample_annotations(results_df: pd.DataFrame, 
                             sample_rate: float = 0.1) -> Dict[float, str]:
    """
    Crea un diccionario de anotaciones de muestra para testing.
    
    NOTA: Esta función es solo para demostración. En uso real, las anotaciones
    deben venir de observación manual (video, etiquetado humano, etc.)
    
    Parámetros:
    -----------
    results_df : pd.DataFrame
        DataFrame de resultados
    sample_rate : float
        Fracción de ventanas a incluir (0.0-1.0)
    
    Retorna:
    --------
    Dict[float, str]
        Diccionario {timestamp: behavior}
    """
    n_samples = int(len(results_df) * sample_rate)
    sampled = results_df.sample(n=n_samples, random_state=42)
    
    annotations = {}
    for _, row in sampled.iterrows():
        annotations[float(row['timestamp'])] = row['behavior']
    
    return annotations


def compare_classifiers(results_df: pd.DataFrame,
                       accel_data: np.ndarray,
                       timestamps: np.ndarray,
                       gravity_ref: np.ndarray,
                       g_magnitude: float,
                       intensity_params: Dict[str, float],
                       video_annotations: Dict[float, str]) -> pd.DataFrame:
    """
    Compara el rendimiento de clasificadores absoluto vs relativo.
    
    Parámetros:
    -----------
    results_df : pd.DataFrame
        Resultados usando un clasificador
    accel_data : np.ndarray
        Datos de aceleración originales
    timestamps : np.ndarray
        Timestamps originales
    gravity_ref : np.ndarray
        Vector de gravedad
    g_magnitude : float
        Magnitud de gravedad
    intensity_params : Dict[str, float]
        Parámetros de intensidad
    video_annotations : Dict[float, str]
        Anotaciones manuales
    
    Retorna:
    --------
    pd.DataFrame
        Comparación de métricas
    """
    from .processing import decompose_accelerations, compute_window_features
    from .classifier import classify_absolute, classify_relative
    from .utils import create_windows
    
    print("\n" + "="*70)
    print("COMPARACIÓN DE CLASIFICADORES")
    print("="*70)
    
    # Procesar con ambos clasificadores
    windows = create_windows(accel_data, window_size=config.WINDOW_SIZE)
    
    results_absolute = []
    results_relative = []
    
    for i, window in enumerate(windows):
        window_start_idx = i * config.WINDOW_SIZE
        timestamp = timestamps[window_start_idx]
        
        components = decompose_accelerations(window, gravity_ref, g_magnitude)
        features = compute_window_features(components, intensity_params)
        
        behavior_abs = classify_absolute(features)
        behavior_rel = classify_relative(features)
        
        results_absolute.append({'timestamp': timestamp, 'behavior': behavior_abs})
        results_relative.append({'timestamp': timestamp, 'behavior': behavior_rel})
    
    df_abs = pd.DataFrame(results_absolute)
    df_rel = pd.DataFrame(results_relative)
    
    # Evaluar contra ground truth
    print("\nCLASIFICADOR ABSOLUTO:")
    aligned_abs = interactive_threshold_tuning(df_abs, video_annotations)
    acc_abs = aligned_abs['correct'].mean()
    
    print("\nCLASIFICADOR RELATIVO:")
    aligned_rel = interactive_threshold_tuning(df_rel, video_annotations)
    acc_rel = aligned_rel['correct'].mean()
    
    # Comparación
    print("\n" + "="*70)
    print("RESUMEN DE COMPARACIÓN")
    print("="*70)
    print(f"Accuracy Absoluto: {acc_abs:.2%}")
    print(f"Accuracy Relativo: {acc_rel:.2%}")
    print(f"Diferencia: {(acc_rel - acc_abs):.2%}")
    
    if acc_rel > acc_abs:
        print("\n✓ El clasificador RELATIVO (con calibración) es mejor")
    elif acc_abs > acc_rel:
        print("\n⚠️  El clasificador ABSOLUTO es mejor (revisar calibración)")
    else:
        print("\n≈ Ambos clasificadores tienen rendimiento similar")
    
    print("="*70 + "\n")
    
    comparison = pd.DataFrame({
        'classifier': ['Absolute', 'Relative'],
        'accuracy': [acc_abs, acc_rel],
        'improvement': [0, acc_rel - acc_abs]
    })
    
    return comparison


def export_for_labeling(results_df: pd.DataFrame, 
                       output_file: str,
                       sample_rate: float = 0.1) -> None:
    """
    Exporta una muestra de ventanas para etiquetado manual.
    
    Genera un CSV con una muestra aleatoria de ventanas para que
    un humano las etiquete manualmente y crear ground truth.
    
    Parámetros:
    -----------
    results_df : pd.DataFrame
        DataFrame de resultados
    output_file : str
        Ruta del archivo CSV de salida
    sample_rate : float
        Fracción de ventanas a exportar (0.0-1.0)
    """
    n_samples = int(len(results_df) * sample_rate)
    sampled = results_df.sample(n=n_samples, random_state=42)
    
    # Crear DataFrame para etiquetado
    labeling_df = sampled[['timestamp', 'behavior']].copy()
    labeling_df['manual_label'] = ''  # Columna vacía para llenar
    labeling_df['notes'] = ''  # Columna para notas
    
    labeling_df.to_csv(output_file, index=False)
    
    print(f"✓ Exportadas {n_samples} ventanas para etiquetado manual:")
    print(f"  {output_file}")
    print(f"\nInstrucciones:")
    print(f"  1. Abrir {output_file} en Excel u otro editor")
    print(f"  2. Llenar columna 'manual_label' con comportamiento observado")
    print(f"  3. Opciones: {', '.join(config.ALL_BEHAVIORS)}")
    print(f"  4. Guardar y usar con interactive_threshold_tuning()")
