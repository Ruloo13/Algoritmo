"""
Comparación de clasificación automática vs observación manual
==============================================================

Compara los resultados del algoritmo con etiquetas manuales ground truth.
Calcula métricas de precisión, recall, F1-score y matriz de confusión.
"""

import pandas as pd
import numpy as np
from sklearn.metrics import confusion_matrix, classification_report, accuracy_score
import matplotlib.pyplot as plt
import seaborn as sns

def cargar_ground_truth(filepath):
    """
    Carga archivo con etiquetas manuales.
    Formato: timestamp,accel_x,accel_y,accel_z,WALKING,RUMINATING,GRAZING,RESTING
    """
    df = pd.read_csv(filepath)
    
    # Convertir columnas binarias a una sola columna de comportamiento
    behavior_cols = ['WALKING', 'RUMINATING', 'GRAZING', 'RESTING']
    
    def get_behavior(row):
        for col in behavior_cols:
            if row[col] == 1:
                return col
        return 'OTHER'
    
    df['behavior_real'] = df.apply(get_behavior, axis=1)
    
    return df[['timestamp', 'behavior_real']]


def cargar_resultados(filepath, window_size=150):
    """
    Carga resultados del algoritmo.
    """
    df = pd.read_csv(filepath)
    
    # Asegurarse que la columna de comportamiento esté normalizada
    df['behavior_pred'] = df['behavior'].str.upper()
    
    # Crear índices de ventana basados en la posición
    df['window_start'] = df.index * window_size
    df['window_end'] = df['window_start'] + window_size
    
    return df[['window_start', 'window_end', 'behavior_pred']]


def asignar_comportamientos_a_muestras(df_raw, df_results, window_size=150):
    """
    Asigna el comportamiento predicho a cada muestra individual.
    """
    # Inicializar columna de comportamiento predicho
    df_raw['behavior_pred'] = 'OTHER'
    
    # Para cada ventana de resultados
    for _, window in df_results.iterrows():
        start_idx = int(window['window_start'])
        end_idx = int(window['window_end'])
        behavior = window['behavior_pred']
        
        # Asignar comportamiento a todas las muestras de esa ventana
        if start_idx < len(df_raw):
            actual_end = min(end_idx, len(df_raw))
            df_raw.loc[start_idx:actual_end-1, 'behavior_pred'] = behavior
    
    return df_raw


def normalizar_comportamientos(df):
    """
    Normaliza nombres de comportamientos para comparación.
    """
    # Mapeo de nombres
    mapping = {
        'WALKING': 'WALKING',
        'RUMINATING': 'RUMINATING', 
        'GRAZING': 'GRAZING',
        'RESTING': 'RESTING',
        'OTHER': 'OTHER'
    }
    
    df['behavior_real'] = df['behavior_real'].map(mapping)
    df['behavior_pred'] = df['behavior_pred'].map(mapping)
    
    return df


def calcular_metricas(y_true, y_pred, labels):
    """
    Calcula métricas de clasificación.
    """
    print("\n" + "="*70)
    print("MÉTRICAS DE CLASIFICACIÓN")
    print("="*70)
    
    # Accuracy global
    acc = accuracy_score(y_true, y_pred)
    print(f"\n✓ Accuracy Global: {acc*100:.2f}%")
    
    # Reporte detallado por clase
    print("\nReporte por Comportamiento:")
    print("-"*70)
    report = classification_report(y_true, y_pred, labels=labels, zero_division=0)
    print(report)
    
    # Matriz de confusión
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    
    return acc, cm


def visualizar_matriz_confusion(cm, labels, output_path):
    """
    Genera visualización de matriz de confusión.
    """
    plt.figure(figsize=(10, 8))
    
    # Normalizar por filas (comportamiento real)
    cm_norm = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis]
    
    # Crear heatmap
    sns.heatmap(cm_norm, annot=True, fmt='.2%', cmap='Blues', 
                xticklabels=labels, yticklabels=labels,
                cbar_kws={'label': 'Proporción'})
    
    plt.title('Matriz de Confusión (Normalizada por Fila)', fontsize=14, pad=20)
    plt.xlabel('Comportamiento Predicho', fontsize=12)
    plt.ylabel('Comportamiento Real', fontsize=12)
    plt.tight_layout()
    
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"\n✓ Matriz de confusión guardada: {output_path}")
    plt.close()


def comparar_timeline(df, output_path):
    """
    Visualiza comparación temporal de comportamientos.
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15, 8), sharex=True)
    
    # Mapeo de colores
    color_map = {
        'RESTING': '#3498db',      # Azul
        'RUMINATING': '#9b59b6',   # Púrpura
        'GRAZING': '#2ecc71',      # Verde
        'WALKING': '#e74c3c',      # Rojo
        'OTHER': '#95a5a6'         # Gris
    }
    
    # Crear arrays de colores
    colors_real = [color_map.get(b, '#000000') for b in df['behavior_real']]
    colors_pred = [color_map.get(b, '#000000') for b in df['behavior_pred']]
    
    # Plot comportamiento real
    ax1.scatter(range(len(df)), [1]*len(df), c=colors_real, s=0.5, marker='|')
    ax1.set_ylabel('Comportamiento\nReal', fontsize=11)
    ax1.set_ylim(0.5, 1.5)
    ax1.set_yticks([])
    ax1.grid(True, alpha=0.3)
    
    # Plot comportamiento predicho
    ax2.scatter(range(len(df)), [1]*len(df), c=colors_pred, s=0.5, marker='|')
    ax2.set_ylabel('Comportamiento\nPredicho', fontsize=11)
    ax2.set_ylim(0.5, 1.5)
    ax2.set_yticks([])
    ax2.set_xlabel('Muestra', fontsize=11)
    ax2.grid(True, alpha=0.3)
    
    # Leyenda
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=color_map[b], label=b) 
                      for b in ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']]
    ax1.legend(handles=legend_elements, loc='upper right', ncol=5)
    
    plt.suptitle('Comparación Temporal: Real vs Predicho', fontsize=14, y=0.995)
    plt.tight_layout()
    
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"✓ Timeline comparativo guardado: {output_path}")
    plt.close()


def main():
    print("="*70)
    print("VALIDACIÓN DE CLASIFICACIÓN")
    print("="*70)
    
    # Rutas
    ground_truth_path = 'data/Comparativa/comp_fixed.csv'
    results_path = 'results/dia23_11_57_v6/dia23_11_57_fixed_results.csv'
    output_dir = 'results/dia23_11_57_v6/validation/'
    
    import os
    os.makedirs(output_dir, exist_ok=True)
    
    print("\n[1/5] Cargando datos...")
    df_ground_truth = cargar_ground_truth(ground_truth_path)
    df_results = cargar_resultados(results_path)
    
    print(f"✓ Ground truth: {len(df_ground_truth)} muestras")
    print(f"✓ Resultados: {len(df_results)} ventanas")
    
    print("\n[2/5] Asignando comportamientos predichos a muestras...")
    df_comparison = df_ground_truth.copy()
    df_comparison = asignar_comportamientos_a_muestras(
        df_comparison, df_results, window_size=150
    )
    
    print("\n[3/5] Normalizando nombres de comportamientos...")
    df_comparison = normalizar_comportamientos(df_comparison)
    
    # Verificar distribuciones
    print("\nDistribución Real:")
    print(df_comparison['behavior_real'].value_counts())
    print("\nDistribución Predicha:")
    print(df_comparison['behavior_pred'].value_counts())
    
    print("\n[4/5] Calculando métricas...")
    labels = ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']
    accuracy, cm = calcular_metricas(
        df_comparison['behavior_real'],
        df_comparison['behavior_pred'],
        labels
    )
    
    print("\n[5/5] Generando visualizaciones...")
    visualizar_matriz_confusion(cm, labels, f'{output_dir}matriz_confusion.png')
    comparar_timeline(df_comparison, f'{output_dir}timeline_comparacion.png')
    
    # Guardar resultados
    df_comparison.to_csv(f'{output_dir}comparacion_detallada.csv', index=False)
    print(f"✓ Comparación detallada guardada: {output_dir}comparacion_detallada.csv")
    
    print("\n" + "="*70)
    print("✓ VALIDACIÓN COMPLETADA")
    print("="*70)
    print(f"\nAccuracy final: {accuracy*100:.2f}%")
    print(f"Archivos guardados en: {output_dir}")


if __name__ == '__main__':
    main()
