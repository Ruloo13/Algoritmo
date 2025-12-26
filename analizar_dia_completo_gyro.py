#!/usr/bin/env python3
"""
Análisis detallado del día completo con giroscopio
Visualiza patrones temporales y características de cada comportamiento
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import sys

def analizar_distribucion_temporal(results_df, output_dir):
    """Analiza cómo se distribuyen los comportamientos a lo largo del día"""
    
    # Convertir timestamp a datetime
    results_df['datetime'] = pd.to_datetime(results_df['timestamp'], format='%H:%M:%S.%f', errors='coerce')
    
    # Si falla el parseo, intentar con formato alternativo
    if results_df['datetime'].isna().all():
        results_df['datetime'] = pd.to_datetime(results_df['timestamp'], errors='coerce')
    
    # Extraer hora
    results_df['hour'] = results_df['datetime'].dt.hour
    
    # Contar comportamientos por hora
    hourly_counts = results_df.groupby(['hour', 'behavior']).size().unstack(fill_value=0)
    
    # Crear visualización
    fig, axes = plt.subplots(3, 1, figsize=(15, 12))
    
    # 1. Distribución por hora (stacked bar)
    hourly_counts.plot(kind='bar', stacked=True, ax=axes[0], 
                       color=['green', 'orange', 'blue', 'red', 'gray'])
    axes[0].set_title('Distribución de Comportamientos por Hora', fontsize=14, fontweight='bold')
    axes[0].set_xlabel('Hora del Día')
    axes[0].set_ylabel('Cantidad de Ventanas (15s)')
    axes[0].legend(title='Comportamiento', bbox_to_anchor=(1.05, 1), loc='upper left')
    axes[0].grid(axis='y', alpha=0.3)
    
    # 2. Porcentaje normalizado por hora
    hourly_pct = hourly_counts.div(hourly_counts.sum(axis=1), axis=0) * 100
    hourly_pct.plot(kind='area', ax=axes[1], alpha=0.7,
                    color=['green', 'orange', 'blue', 'red', 'gray'])
    axes[1].set_title('Porcentaje de Comportamientos por Hora', fontsize=14, fontweight='bold')
    axes[1].set_xlabel('Hora del Día')
    axes[1].set_ylabel('Porcentaje (%)')
    axes[1].legend(title='Comportamiento', bbox_to_anchor=(1.05, 1), loc='upper left')
    axes[1].grid(axis='y', alpha=0.3)
    axes[1].set_ylim(0, 100)
    
    # 3. Heatmap de comportamientos
    hourly_pct_t = hourly_pct.T
    sns.heatmap(hourly_pct_t, annot=True, fmt='.1f', cmap='YlOrRd', ax=axes[2],
                cbar_kws={'label': 'Porcentaje (%)'})
    axes[2].set_title('Heatmap: Comportamientos vs Hora', fontsize=14, fontweight='bold')
    axes[2].set_xlabel('Hora del Día')
    axes[2].set_ylabel('Comportamiento')
    
    plt.tight_layout()
    output_path = output_dir / 'distribucion_temporal.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"✓ Gráfico guardado: {output_path}")
    plt.close()
    
    return hourly_counts, hourly_pct


def analizar_features_por_comportamiento(results_df, output_dir):
    """Analiza las características de cada comportamiento clasificado"""
    
    # Features clave a analizar
    accel_features = ['var_total', 'mean_total', 'ratio_vert_horiz']
    gyro_features = ['gyro_mean', 'gyro_var_total', 'gyro_rotation_ratio']
    
    fig, axes = plt.subplots(2, 3, figsize=(18, 12))
    
    behaviors = results_df['behavior'].unique()
    colors = {'RESTING': 'green', 'RUMINATING': 'orange', 'GRAZING': 'blue', 
              'WALKING': 'red', 'OTHER': 'gray'}
    
    # Gráficos de acelerómetro
    for idx, feature in enumerate(accel_features):
        ax = axes[0, idx]
        for behavior in behaviors:
            data = results_df[results_df['behavior'] == behavior][feature]
            ax.hist(data, bins=50, alpha=0.5, label=behavior, 
                   color=colors.get(behavior, 'gray'))
        ax.set_xlabel(feature, fontsize=10)
        ax.set_ylabel('Frecuencia')
        ax.set_title(f'Distribución: {feature}', fontsize=12, fontweight='bold')
        ax.legend()
        ax.set_yscale('log')
        ax.grid(alpha=0.3)
    
    # Gráficos de giroscopio
    for idx, feature in enumerate(gyro_features):
        ax = axes[1, idx]
        for behavior in behaviors:
            data = results_df[results_df['behavior'] == behavior][feature]
            ax.hist(data, bins=50, alpha=0.5, label=behavior,
                   color=colors.get(behavior, 'gray'))
        ax.set_xlabel(feature, fontsize=10)
        ax.set_ylabel('Frecuencia')
        ax.set_title(f'Distribución: {feature}', fontsize=12, fontweight='bold')
        ax.legend()
        ax.set_yscale('log')
        ax.grid(alpha=0.3)
    
    plt.tight_layout()
    output_path = output_dir / 'features_por_comportamiento.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"✓ Gráfico guardado: {output_path}")
    plt.close()


def analizar_boxplots(results_df, output_dir):
    """Boxplots para ver solapamiento entre comportamientos"""
    
    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    
    features = ['var_total', 'mean_total', 'ratio_vert_horiz',
                'gyro_mean', 'gyro_var_total', 'gyro_rotation_ratio']
    
    for idx, feature in enumerate(features):
        row = idx // 3
        col = idx % 3
        ax = axes[row, col]
        
        results_df.boxplot(column=feature, by='behavior', ax=ax)
        ax.set_title(f'{feature}')
        ax.set_xlabel('Comportamiento')
        ax.set_ylabel(feature)
        plt.sca(ax)
        plt.xticks(rotation=45)
    
    plt.suptitle('Boxplots: Features por Comportamiento', fontsize=16, fontweight='bold', y=1.02)
    plt.tight_layout()
    output_path = output_dir / 'boxplots_comportamientos.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"✓ Gráfico guardado: {output_path}")
    plt.close()


def analizar_timeline_sensores(results_df, raw_csv, output_dir):
    """Visualiza timeline con valores crudos de sensores"""
    
    # Cargar datos crudos
    raw_df = pd.read_csv(raw_csv)
    
    # Tomar cada N muestras para no saturar el gráfico
    step = 100
    raw_sample = raw_df.iloc[::step].copy()
    
    # Asignar comportamiento a cada muestra
    window_size = 150
    raw_sample['window_idx'] = raw_sample.index // step // window_size
    raw_sample = raw_sample.merge(
        results_df[['behavior']].reset_index().rename(columns={'index': 'window_idx'}),
        on='window_idx',
        how='left'
    )
    
    fig, axes = plt.subplots(2, 1, figsize=(20, 10), sharex=True)
    
    # Colores por comportamiento
    colors = {'RESTING': 'green', 'RUMINATING': 'orange', 'GRAZING': 'blue', 
              'WALKING': 'red', 'OTHER': 'gray'}
    raw_sample['color'] = raw_sample['behavior'].map(colors).fillna('black')
    
    # 1. Acelerómetro
    axes[0].scatter(raw_sample.index, raw_sample['accel_x'], 
                    c=raw_sample['color'], s=1, alpha=0.5, label='accel_x')
    axes[0].scatter(raw_sample.index, raw_sample['accel_y'], 
                    c=raw_sample['color'], s=1, alpha=0.5, label='accel_y')
    axes[0].scatter(raw_sample.index, raw_sample['accel_z'], 
                    c=raw_sample['color'], s=1, alpha=0.5, label='accel_z')
    axes[0].set_ylabel('Aceleración (miliG)', fontsize=12)
    axes[0].set_title('Timeline: Acelerómetro (color = comportamiento)', fontsize=14, fontweight='bold')
    axes[0].legend()
    axes[0].grid(alpha=0.3)
    
    # 2. Giroscopio
    axes[1].scatter(raw_sample.index, raw_sample['gyro_x'], 
                    c=raw_sample['color'], s=1, alpha=0.5, label='gyro_x')
    axes[1].scatter(raw_sample.index, raw_sample['gyro_y'], 
                    c=raw_sample['color'], s=1, alpha=0.5, label='gyro_y')
    axes[1].scatter(raw_sample.index, raw_sample['gyro_z'], 
                    c=raw_sample['color'], s=1, alpha=0.5, label='gyro_z')
    axes[1].set_ylabel('Velocidad Angular (deg/s)', fontsize=12)
    axes[1].set_title('Timeline: Giroscopio (color = comportamiento)', fontsize=14, fontweight='bold')
    axes[1].set_xlabel('Muestra (cada 100)', fontsize=12)
    axes[1].legend()
    axes[1].grid(alpha=0.3)
    
    # Leyenda de colores
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=colors[b], label=b) 
                      for b in ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']]
    fig.legend(handles=legend_elements, loc='upper right', title='Comportamiento')
    
    plt.tight_layout()
    output_path = output_dir / 'timeline_sensores.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"✓ Gráfico guardado: {output_path}")
    plt.close()


def generar_reporte_estadistico(results_df, hourly_counts, output_dir):
    """Genera reporte textual con estadísticas detalladas"""
    
    output_path = output_dir / 'analisis_detallado.txt'
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("ANÁLISIS DETALLADO DEL DÍA COMPLETO\n")
        f.write("="*80 + "\n\n")
        
        # Resumen general
        f.write("1. RESUMEN GENERAL\n")
        f.write("-"*80 + "\n")
        total_windows = len(results_df)
        duration_hours = total_windows * 150 / 10 / 3600
        f.write(f"Total de ventanas: {total_windows}\n")
        f.write(f"Duración: {duration_hours:.2f} horas\n\n")
        
        # Distribución de comportamientos
        f.write("2. DISTRIBUCIÓN DE COMPORTAMIENTOS\n")
        f.write("-"*80 + "\n")
        behavior_counts = results_df['behavior'].value_counts()
        for behavior, count in behavior_counts.items():
            pct = count / total_windows * 100
            hours = count * 150 / 10 / 3600
            f.write(f"{behavior:15s}: {count:5d} ventanas ({pct:5.1f}%) = {hours:5.2f} horas\n")
        f.write("\n")
        
        # Estadísticas por comportamiento
        f.write("3. ESTADÍSTICAS DE FEATURES POR COMPORTAMIENTO\n")
        f.write("-"*80 + "\n")
        for behavior in results_df['behavior'].unique():
            subset = results_df[results_df['behavior'] == behavior]
            f.write(f"\n{behavior}:\n")
            f.write(f"  Acelerómetro:\n")
            f.write(f"    var_total:       media={subset['var_total'].mean():8.2f}, std={subset['var_total'].std():8.2f}\n")
            f.write(f"    mean_total:      media={subset['mean_total'].mean():8.2f}, std={subset['mean_total'].std():8.2f}\n")
            f.write(f"    ratio_vert_hor:  media={subset['ratio_vert_horiz'].mean():8.2f}, std={subset['ratio_vert_horiz'].std():8.2f}\n")
            f.write(f"  Giroscopio:\n")
            f.write(f"    gyro_mean:       media={subset['gyro_mean'].mean():8.2f}, std={subset['gyro_mean'].std():8.2f}\n")
            f.write(f"    gyro_var_total:  media={subset['gyro_var_total'].mean():8.2f}, std={subset['gyro_var_total'].std():8.2f}\n")
            f.write(f"    gyro_rot_ratio:  media={subset['gyro_rotation_ratio'].mean():8.2f}, std={subset['gyro_rotation_ratio'].std():8.2f}\n")
        
        f.write("\n")
        f.write("4. DISTRIBUCIÓN POR HORA\n")
        f.write("-"*80 + "\n")
        f.write(hourly_counts.to_string())
        f.write("\n")
        
        # Comparación con expectativa biológica
        f.write("\n5. COMPARACIÓN CON EXPECTATIVA BIOLÓGICA (24h)\n")
        f.write("-"*80 + "\n")
        expected = {'RESTING': 8, 'RUMINATING': 8, 'GRAZING': 8}
        f.write(f"{'Comportamiento':<15} {'Esperado':>10} {'Observado':>10} {'Diferencia':>12}\n")
        f.write("-"*80 + "\n")
        for behavior, exp_hours in expected.items():
            if behavior in behavior_counts:
                obs_hours = behavior_counts[behavior] * 150 / 10 / 3600
                diff = obs_hours - exp_hours
                f.write(f"{behavior:<15} {exp_hours:>8.1f}h {obs_hours:>9.1f}h {diff:>+10.1f}h\n")
            else:
                f.write(f"{behavior:<15} {exp_hours:>8.1f}h {'0.0':>9s}h {-exp_hours:>+10.1f}h\n")
    
    print(f"✓ Reporte guardado: {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python analizar_dia_completo_gyro.py <results_csv> <raw_csv>")
        print("Ejemplo: python analizar_dia_completo_gyro.py results/data_105_128_gyro_consolidated_results.csv data/raw/data_gyro/data_105_128_gyro_consolidated.csv")
        sys.exit(1)
    
    results_csv = sys.argv[1]
    raw_csv = sys.argv[2]
    
    # Crear directorio de salida
    output_dir = Path(results_csv).parent / 'analisis_dia_completo'
    output_dir.mkdir(exist_ok=True)
    
    print("\n" + "="*80)
    print("ANÁLISIS DETALLADO DEL DÍA COMPLETO")
    print("="*80)
    print(f"Archivo de resultados: {results_csv}")
    print(f"Archivo de datos crudos: {raw_csv}")
    print(f"Directorio de salida: {output_dir}")
    print()
    
    # Cargar datos
    print("[1/6] Cargando datos...")
    results_df = pd.read_csv(results_csv)
    print(f"✓ {len(results_df)} ventanas cargadas")
    
    # Análisis 1: Distribución temporal
    print("\n[2/6] Analizando distribución temporal...")
    hourly_counts, hourly_pct = analizar_distribucion_temporal(results_df, output_dir)
    
    # Análisis 2: Features por comportamiento
    print("\n[3/6] Analizando features por comportamiento...")
    analizar_features_por_comportamiento(results_df, output_dir)
    
    # Análisis 3: Boxplots
    print("\n[4/6] Generando boxplots...")
    analizar_boxplots(results_df, output_dir)
    
    # Análisis 4: Timeline de sensores
    print("\n[5/6] Generando timeline de sensores...")
    analizar_timeline_sensores(results_df, raw_csv, output_dir)
    
    # Análisis 5: Reporte estadístico
    print("\n[6/6] Generando reporte estadístico...")
    generar_reporte_estadistico(results_df, hourly_counts, output_dir)
    
    print("\n" + "="*80)
    print("✓ ANÁLISIS COMPLETADO")
    print("="*80)
    print(f"\nArchivos generados en: {output_dir}/")
    print("  - distribucion_temporal.png")
    print("  - features_por_comportamiento.png")
    print("  - boxplots_comportamientos.png")
    print("  - timeline_sensores.png")
    print("  - analisis_detallado.txt")
