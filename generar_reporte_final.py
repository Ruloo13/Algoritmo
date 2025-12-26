"""
Reporte de Comparación Completa
================================

Compara resultados con y sin giroscopio + validación GPS.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import numpy as np


def generar_reporte_completo(dataset_name: str,
                            results_sin_gyro: str,
                            results_con_gyro: str,
                            gps_file: str,
                            output_dir: str):
    """
    Genera reporte completo con comparación y validación GPS.
    """
    print("\n" + "="*70)
    print(f"REPORTE COMPLETO: {dataset_name}")
    print("="*70)
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # ===================================================================
    # PARTE 1: Comparación Sin Gyro vs Con Gyro
    # ===================================================================
    print("\n[1/3] Comparación Sin Gyro vs Con Gyro...")
    
    df_sin = pd.read_csv(results_sin_gyro)
    df_con = pd.read_csv(results_con_gyro)
    
    behaviors_sin = df_sin['behavior'].value_counts()
    behaviors_con = df_con['behavior'].value_counts()
    
    all_behaviors = sorted(set(behaviors_sin.index) | set(behaviors_con.index))
    
    print("\n" + "-"*70)
    print(f"{'Comportamiento':<15} {'Sin Gyro':>15} {'Con Gyro':>15} {'Diferencia':>15}")
    print("-"*70)
    
    comparison_data = []
    for behavior in all_behaviors:
        count_sin = behaviors_sin.get(behavior, 0)
        count_con = behaviors_con.get(behavior, 0)
        pct_sin = (count_sin / len(df_sin)) * 100
        pct_con = (count_con / len(df_con)) * 100
        diff = pct_con - pct_sin
        
        comparison_data.append({
            'Comportamiento': behavior,
            'Sin_Gyro_pct': pct_sin,
            'Con_Gyro_pct': pct_con,
            'Diferencia_pct': diff,
            'Sin_Gyro_count': count_sin,
            'Con_Gyro_count': count_con
        })
        
        print(f"{behavior:<15} {count_sin:>5} ({pct_sin:>5.1f}%) {count_con:>5} ({pct_con:>5.1f}%)  {diff:>6.1f}%")
    
    print("-"*70)
    
    df_comparison = pd.DataFrame(comparison_data)
    
    # ===================================================================
    # PARTE 2: Validación GPS
    # ===================================================================
    print("\n[2/3] Validación GPS (Con Gyro)...")
    
    # Cargar GPS
    gps_df = pd.read_csv(gps_file)
    
    # Calcular velocidades
    from validar_con_gps import calcular_velocidad_gps, correlacionar_gps_comportamiento
    
    gps_velocity_df = calcular_velocidad_gps(gps_df, window_seconds=15.0)
    df_merged = correlacionar_gps_comportamiento(df_con, gps_velocity_df)
    
    print("\n" + "-"*70)
    print(f"{'Comportamiento':<15} {'Ventanas':>10} {'Vel. Media (m/s)':>18} {'Vel. (km/h)':>15}")
    print("-"*70)
    
    gps_stats = []
    for behavior in sorted(df_merged['behavior'].unique()):
        behavior_df = df_merged[df_merged['behavior'] == behavior]
        speed_mean = behavior_df['speed_m_s'].mean()
        speed_km_h = speed_mean * 3.6
        
        gps_stats.append({
            'Comportamiento': behavior,
            'Ventanas': len(behavior_df),
            'Velocidad_m_s': speed_mean,
            'Velocidad_km_h': speed_km_h
        })
        
        print(f"{behavior:<15} {len(behavior_df):>10} {speed_mean:>18.3f} {speed_km_h:>15.2f}")
    
    print("-"*70)
    
    df_gps_stats = pd.DataFrame(gps_stats)
    
    # ===================================================================
    # PARTE 3: Visualizaciones
    # ===================================================================
    print("\n[3/3] Generando visualizaciones...")
    
    colors = {
        'RESTING': '#3498db',
        'RUMINATING': '#9b59b6',
        'GRAZING': '#2ecc71',
        'WALKING': '#e74c3c',
        'OTHER': '#95a5a6'
    }
    
    # -------------------------------------------------------------------
    # GRÁFICO 1: Comparación barras (Sin Gyro vs Con Gyro)
    # -------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(14, 6))
    
    x = np.arange(len(all_behaviors))
    width = 0.35
    
    pct_sin = [df_comparison[df_comparison['Comportamiento'] == b]['Sin_Gyro_pct'].values[0] 
               for b in all_behaviors]
    pct_con = [df_comparison[df_comparison['Comportamiento'] == b]['Con_Gyro_pct'].values[0] 
               for b in all_behaviors]
    
    bars1 = ax.bar(x - width/2, pct_sin, width, label='Sin Giroscopio', 
                   alpha=0.8, color='steelblue')
    bars2 = ax.bar(x + width/2, pct_con, width, label='Con Giroscopio', 
                   alpha=0.8, color='coral')
    
    ax.set_xlabel('Comportamiento', fontsize=12, fontweight='bold')
    ax.set_ylabel('Porcentaje (%)', fontsize=12, fontweight='bold')
    ax.set_title(f'{dataset_name}: Comparación Con/Sin Giroscopio', 
                 fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(all_behaviors, rotation=45, ha='right')
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3, axis='y')
    
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.1f}%', ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_path / 'comparacion_con_sin_gyro.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("  ✓ Comparación Sin/Con Gyro guardada")
    
    # -------------------------------------------------------------------
    # GRÁFICO 2: Validación GPS - Boxplot velocidades
    # -------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(12, 6))
    
    behavior_order = [b for b in ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER'] 
                     if b in df_merged['behavior'].unique()]
    
    sns.boxplot(data=df_merged, x='behavior', y='speed_m_s', order=behavior_order,
                palette=colors, ax=ax)
    
    ax.set_xlabel('Comportamiento Clasificado', fontsize=12, fontweight='bold')
    ax.set_ylabel('Velocidad GPS (m/s)', fontsize=12, fontweight='bold')
    ax.set_title(f'{dataset_name}: Validación GPS - Velocidad por Comportamiento', 
                 fontsize=14, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig(output_path / 'validacion_gps_boxplot.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("  ✓ Validación GPS - Boxplot guardado")
    
    # -------------------------------------------------------------------
    # GRÁFICO 3: Comparación triple (Sin Gyro, Con Gyro, GPS Velocidad)
    # -------------------------------------------------------------------
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 5))
    
    # Subplot 1: Sin Gyro
    pie_colors1 = [colors.get(b, 'gray') for b in behaviors_sin.index]
    ax1.pie(behaviors_sin.values, labels=behaviors_sin.index, autopct='%1.1f%%',
            colors=pie_colors1, startangle=90)
    ax1.set_title(f'Sin Giroscopio\n({len(df_sin)} ventanas)', 
                  fontsize=11, fontweight='bold')
    
    # Subplot 2: Con Gyro
    pie_colors2 = [colors.get(b, 'gray') for b in behaviors_con.index]
    ax2.pie(behaviors_con.values, labels=behaviors_con.index, autopct='%1.1f%%',
            colors=pie_colors2, startangle=90)
    ax2.set_title(f'Con Giroscopio\n({len(df_con)} ventanas)', 
                  fontsize=11, fontweight='bold')
    
    # Subplot 3: Velocidad GPS media por comportamiento
    behavior_speeds = []
    behavior_labels = []
    behavior_colors = []
    
    for behavior in behavior_order:
        if behavior in df_gps_stats['Comportamiento'].values:
            speed = df_gps_stats[df_gps_stats['Comportamiento'] == behavior]['Velocidad_m_s'].values[0]
            behavior_speeds.append(speed)
            behavior_labels.append(behavior)
            behavior_colors.append(colors.get(behavior, 'gray'))
    
    bars = ax3.bar(range(len(behavior_speeds)), behavior_speeds, color=behavior_colors, alpha=0.8)
    ax3.set_xticks(range(len(behavior_labels)))
    ax3.set_xticklabels(behavior_labels, rotation=45, ha='right')
    ax3.set_ylabel('Velocidad GPS (m/s)', fontsize=11, fontweight='bold')
    ax3.set_title('Validación GPS\n(Velocidad Media)', fontsize=11, fontweight='bold')
    ax3.grid(True, alpha=0.3, axis='y')
    
    for bar in bars:
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.2f}', ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_path / 'comparacion_triple.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("  ✓ Comparación triple guardada")
    
    # ===================================================================
    # Guardar CSVs
    # ===================================================================
    df_comparison.to_csv(output_path / 'comparacion_tabla.csv', index=False)
    df_gps_stats.to_csv(output_path / 'gps_validacion_tabla.csv', index=False)
    df_merged.to_csv(output_path / 'datos_correlacionados_gps.csv', index=False)
    
    print(f"\n✓ Archivos guardados en: {output_dir}/")
    print("="*70 + "\n")
    
    return df_comparison, df_gps_stats


if __name__ == "__main__":
    # Generar reporte para dataset grande
    generar_reporte_completo(
        dataset_name="data_105_128 (24 horas)",
        results_sin_gyro="results/data_105_128_consolidated_results.csv",  # Sin gyro
        results_con_gyro="results/data_105_128_gyro_consolidated_results.csv",  # Con gyro v6
        gps_file="data/raw/data_gps/data_105_128_gps.csv",
        output_dir="results/reporte_final_105_128"
    )
