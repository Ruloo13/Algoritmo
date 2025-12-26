"""
Análisis de ventanas clasificadas como OTHER
=============================================

Ayuda a entender por qué ciertas ventanas no se clasifican
y sugiere ajustes de umbrales.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import json

def analizar_other(csv_results, calibration_json):
    """
    Analiza las ventanas OTHER para sugerir mejoras.
    """
    print("="*70)
    print("ANÁLISIS DE VENTANAS OTHER")
    print("="*70)
    
    # Cargar datos
    df = pd.read_csv(csv_results)
    
    with open(calibration_json, 'r') as f:
        calib = json.load(f)
    
    baseline_var = calib['intensity_params']['baseline_var']
    grazing_var = calib['intensity_params']['grazing_var']
    walking_var = calib['intensity_params']['walking_var']
    
    print(f"\n📊 Distribución actual:")
    print(df['behavior'].value_counts())
    print(f"\nOTHER: {len(df[df['behavior']=='OTHER'])} ventanas ({len(df[df['behavior']=='OTHER'])/len(df)*100:.1f}%)")
    
    # Filtrar solo OTHER
    df_other = df[df['behavior'] == 'OTHER'].copy()
    
    if len(df_other) == 0:
        print("\n✓ No hay ventanas OTHER para analizar")
        return
    
    print(f"\n🔍 Analizando {len(df_other)} ventanas OTHER...")
    print("-"*70)
    
    # Calcular features normalizados
    df_other['var_norm'] = df_other['var_total'] / baseline_var
    df_other['ratio_grazing'] = df_other['var_total'] / grazing_var
    df_other['ratio_walking'] = df_other['var_total'] / walking_var
    
    # Estadísticas
    print("\nEstadísticas de ventanas OTHER:")
    print(f"  Varianza total:")
    print(f"    Min:    {df_other['var_total'].min():.2f}")
    print(f"    Median: {df_other['var_total'].median():.2f}")
    print(f"    Mean:   {df_other['var_total'].mean():.2f}")
    print(f"    Max:    {df_other['var_total'].max():.2f}")
    
    print(f"\n  Varianza normalizada (vs baseline={baseline_var:.2f}):")
    print(f"    Min:    {df_other['var_norm'].min():.2f}×")
    print(f"    Median: {df_other['var_norm'].median():.2f}×")
    print(f"    Mean:   {df_other['var_norm'].mean():.2f}×")
    print(f"    Max:    {df_other['var_norm'].max():.2f}×")
    
    print(f"\n  Ratio vertical/horizontal:")
    print(f"    Min:    {df_other['ratio_vert_horiz'].min():.2f}")
    print(f"    Median: {df_other['ratio_vert_horiz'].median():.2f}")
    print(f"    Mean:   {df_other['ratio_vert_horiz'].mean():.2f}")
    print(f"    Max:    {df_other['ratio_vert_horiz'].max():.2f}")
    
    # Clasificar en grupos
    print("\n📋 Clasificación de ventanas OTHER:")
    print("-"*70)
    
    # Grupo 1: Muy quietas (posibles RESTING o RUMINATING)
    very_quiet = df_other[df_other['var_norm'] < 2.5]
    print(f"\n1. MUY QUIETAS (var_norm < 2.5): {len(very_quiet)} ventanas")
    if len(very_quiet) > 0:
        print(f"   → Podrían ser RESTING o RUMINATING")
        print(f"   → Varianza promedio: {very_quiet['var_total'].mean():.2f}")
        print(f"   → Ratio V/H promedio: {very_quiet['ratio_vert_horiz'].mean():.2f}")
    
    # Grupo 2: Actividad media (posibles RUMINATING o GRAZING)
    medium_activity = df_other[(df_other['var_norm'] >= 2.5) & (df_other['var_norm'] < 20)]
    print(f"\n2. ACTIVIDAD MEDIA (2.5 ≤ var_norm < 20): {len(medium_activity)} ventanas")
    if len(medium_activity) > 0:
        vertical_dominant = medium_activity[medium_activity['ratio_vert_horiz'] > 0.8]
        horizontal_dominant = medium_activity[medium_activity['ratio_vert_horiz'] <= 0.8]
        print(f"   → Vertical dominante: {len(vertical_dominant)} (posible RUMINATING/GRAZING)")
        print(f"   → Horizontal dominante: {len(horizontal_dominant)} (posible movimiento lateral)")
    
    # Grupo 3: Actividad alta (posibles WALKING)
    high_activity = df_other[df_other['var_norm'] >= 20]
    print(f"\n3. ACTIVIDAD ALTA (var_norm ≥ 20): {len(high_activity)} ventanas")
    if len(high_activity) > 0:
        print(f"   → Podrían ser WALKING o movimientos bruscos")
        print(f"   → Varianza promedio: {high_activity['var_total'].mean():.2f}")
        print(f"   → Ratio V/H promedio: {high_activity['ratio_vert_horiz'].mean():.2f}")
    
    # Sugerencias
    print("\n" + "="*70)
    print("💡 SUGERENCIAS DE AJUSTE")
    print("="*70)
    
    print("\nEn config.py, podés ajustar:")
    
    if len(very_quiet) > 0:
        print(f"\n1. RELATIVE_RESTING_FACTOR: cambiar de 2.0 a {very_quiet['var_norm'].max() + 0.5:.1f}")
        print(f"   → Capturará {len(very_quiet)} ventanas adicionales como RESTING")
    
    if len(medium_activity) > 0:
        vert_dom = medium_activity[medium_activity['ratio_vert_horiz'] > 0.5]
        if len(vert_dom) > 0:
            max_ratio = medium_activity['ratio_grazing'].max()
            print(f"\n2. RELATIVE_GRAZING_MAX: cambiar de 2.0 a {max_ratio + 0.3:.1f}")
            print(f"   → Capturará más ventanas como GRAZING/RUMINATING")
            
            min_ratio_vh = vert_dom['ratio_vert_horiz'].min()
            print(f"   RELATIVE_GRAZING_RATIO: cambiar de 0.8 a {min_ratio_vh - 0.1:.1f}")
            print(f"   → Menos estricto con orientación vertical")
    
    if len(high_activity) > 0:
        min_ratio_walk = high_activity['ratio_walking'].min()
        print(f"\n3. RELATIVE_WALKING_FACTOR: cambiar de 0.4 a {min_ratio_walk - 0.05:.2f}")
        print(f"   → Capturará {len(high_activity)} ventanas adicionales como WALKING")
    
    # Visualización
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # Plot 1: Scatter var_total vs ratio_vert_horiz (todas las ventanas)
    ax = axes[0, 0]
    for behavior in df['behavior'].unique():
        mask = df['behavior'] == behavior
        if behavior == 'OTHER':
            ax.scatter(df[mask]['ratio_vert_horiz'], df[mask]['var_total'], 
                      label=behavior, alpha=0.7, s=50, edgecolor='black', linewidth=1)
        else:
            ax.scatter(df[mask]['ratio_vert_horiz'], df[mask]['var_total'], 
                      label=behavior, alpha=0.5, s=30)
    
    ax.set_xlabel('Ratio Vertical/Horizontal', fontweight='bold')
    ax.set_ylabel('Varianza Total', fontweight='bold')
    ax.set_title('Todas las Ventanas: Varianza vs Ratio V/H', fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.set_yscale('log')
    
    # Plot 2: Histograma de varianza normalizada (solo OTHER)
    ax = axes[0, 1]
    ax.hist(df_other['var_norm'], bins=30, alpha=0.7, edgecolor='black')
    ax.axvline(2.0, color='red', linestyle='--', label='RESTING threshold (2.0×)')
    ax.axvline(5.0, color='orange', linestyle='--', label='RUMINATING max (5.0×)')
    ax.set_xlabel('Varianza Normalizada (×baseline)', fontweight='bold')
    ax.set_ylabel('Frecuencia', fontweight='bold')
    ax.set_title('Distribución de Varianza (solo OTHER)', fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Plot 3: Histograma de ratio V/H (solo OTHER)
    ax = axes[1, 0]
    ax.hist(df_other['ratio_vert_horiz'], bins=30, alpha=0.7, edgecolor='black')
    ax.axvline(0.8, color='green', linestyle='--', label='GRAZING threshold (0.8)')
    ax.axvline(1.2, color='red', linestyle='--', label='WALKING threshold (1.2)')
    ax.set_xlabel('Ratio Vertical/Horizontal', fontweight='bold')
    ax.set_ylabel('Frecuencia', fontweight='bold')
    ax.set_title('Distribución de Ratio V/H (solo OTHER)', fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Plot 4: Scatter var_norm vs ratio_vert_horiz (solo OTHER coloreado por grupos)
    ax = axes[1, 1]
    colors = []
    for _, row in df_other.iterrows():
        if row['var_norm'] < 2.5:
            colors.append('blue')
        elif row['var_norm'] < 20:
            colors.append('orange')
        else:
            colors.append('red')
    
    ax.scatter(df_other['ratio_vert_horiz'], df_other['var_norm'], 
              c=colors, alpha=0.7, s=50, edgecolor='black', linewidth=0.5)
    ax.set_xlabel('Ratio Vertical/Horizontal', fontweight='bold')
    ax.set_ylabel('Varianza Normalizada (×baseline)', fontweight='bold')
    ax.set_title('Ventanas OTHER: Grupos de Actividad', fontweight='bold')
    
    # Leyenda manual
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='blue', label='Muy quietas (< 2.5×)'),
        Patch(facecolor='orange', label='Media (2.5-20×)'),
        Patch(facecolor='red', label='Alta (≥ 20×)')
    ]
    ax.legend(handles=legend_elements)
    ax.grid(True, alpha=0.3)
    ax.set_yscale('log')
    
    plt.tight_layout()
    plt.savefig('results/data_95_103_v2/plots/analisis_other.png', dpi=150, bbox_inches='tight')
    print("\n✓ Gráfico guardado: results/data_95_103_v2/plots/analisis_other.png")
    
    plt.close()
    
    print("\n" + "="*70)
    print("✓ ANÁLISIS COMPLETADO")
    print("="*70)


if __name__ == '__main__':
    analizar_other(
        'results/data_95_103_v2/data_95_103_consolidated_results.csv',
        'results/data_95_103_v2/data_95_103_consolidated_calibration.json'
    )
