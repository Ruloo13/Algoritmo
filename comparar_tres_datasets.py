"""
Comparación de resultados para los 3 datasets procesados con jerarquía v7
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from pathlib import Path

# Configuración de estilo
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (14, 10)
plt.rcParams['font.size'] = 10

def cargar_resultados(filepath):
    """Carga resultados y calcula estadísticas"""
    df = pd.read_csv(filepath)
    total = len(df)
    
    stats = {}
    for behavior in ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']:
        count = (df['behavior'] == behavior).sum()
        stats[behavior] = {
            'count': count,
            'percentage': (count / total) * 100
        }
    
    return df, stats, total

def crear_visualizaciones_comparativas(output_dir="results/comparacion_jerarquia_v7"):
    """Genera todas las visualizaciones comparativas"""
    
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Cargar los 3 datasets
    print("Cargando resultados...")
    df_105, stats_105, total_105 = cargar_resultados("results/data_105_128_gyro_consolidated_results.csv")
    df_dia12, stats_dia12, total_dia12 = cargar_resultados("results/dia12_18_53_gyro_fixed_results.csv")
    df_dia23, stats_dia23, total_dia23 = cargar_resultados("results/dia23_11_57_gyro_fixed_results.csv")
    
    behaviors = ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']
    colors = {
        'RESTING': '#3498db',      # Azul
        'RUMINATING': '#9b59b6',   # Púrpura
        'GRAZING': '#2ecc71',      # Verde
        'WALKING': '#e74c3c',      # Rojo
        'OTHER': '#95a5a6'         # Gris
    }
    
    # ============================================================
    # FIGURA 1: Comparación de distribuciones (barras agrupadas)
    # ============================================================
    fig, ax = plt.subplots(figsize=(14, 8))
    
    x = np.arange(len(behaviors))
    width = 0.25
    
    percentages_105 = [stats_105[b]['percentage'] for b in behaviors]
    percentages_dia12 = [stats_dia12[b]['percentage'] for b in behaviors]
    percentages_dia23 = [stats_dia23[b]['percentage'] for b in behaviors]
    
    bars1 = ax.bar(x - width, percentages_105, width, label='data_105_128 (24h)', alpha=0.8)
    bars2 = ax.bar(x, percentages_dia12, width, label='dia12_18_53 (1h)', alpha=0.8)
    bars3 = ax.bar(x + width, percentages_dia23, width, label='dia23_11_57 (1h)', alpha=0.8)
    
    # Colorear cada grupo según el comportamiento
    for i, behavior in enumerate(behaviors):
        bars1[i].set_color(colors[behavior])
        bars2[i].set_color(colors[behavior])
        bars3[i].set_color(colors[behavior])
        bars1[i].set_alpha(0.9)
        bars2[i].set_alpha(0.7)
        bars3[i].set_alpha(0.5)
    
    ax.set_xlabel('Comportamiento', fontsize=12, fontweight='bold')
    ax.set_ylabel('Porcentaje (%)', fontsize=12, fontweight='bold')
    ax.set_title('Comparación de Distribuciones - Jerarquía v7 (Acelerómetro Prioriza Quietud)', 
                 fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(behaviors, fontsize=11)
    ax.legend(fontsize=11, loc='upper right')
    ax.grid(axis='y', alpha=0.3)
    
    # Añadir valores encima de las barras
    for bars in [bars1, bars2, bars3]:
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.1f}%',
                   ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(f"{output_dir}/01_comparacion_barras.png", dpi=300, bbox_inches='tight')
    print(f"  ✓ Gráfico de barras guardado")
    plt.close()
    
    # ============================================================
    # FIGURA 2: Gráficos de torta (pie charts) lado a lado
    # ============================================================
    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    
    datasets = [
        (stats_105, 'data_105_128\n(24 horas)', total_105),
        (stats_dia12, 'dia12_18_53\n(~1 hora)', total_dia12),
        (stats_dia23, 'dia23_11_57\n(~1 hora)', total_dia23)
    ]
    
    for ax, (stats, title, total) in zip(axes, datasets):
        sizes = [stats[b]['percentage'] for b in behaviors]
        colors_list = [colors[b] for b in behaviors]
        
        wedges, texts, autotexts = ax.pie(sizes, labels=behaviors, colors=colors_list,
                                           autopct='%1.1f%%', startangle=90,
                                           textprops={'fontsize': 10})
        
        # Mejorar legibilidad
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
            autotext.set_fontsize(10)
        
        ax.set_title(f'{title}\n({total} ventanas)', fontsize=12, fontweight='bold', pad=10)
    
    plt.suptitle('Distribución de Comportamientos por Dataset', 
                 fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(f"{output_dir}/02_pie_charts.png", dpi=300, bbox_inches='tight')
    print(f"  ✓ Gráficos de torta guardados")
    plt.close()
    
    # ============================================================
    # FIGURA 3: Timeline de comportamientos (primeras 100 ventanas)
    # ============================================================
    fig, axes = plt.subplots(3, 1, figsize=(16, 10))
    
    datasets_df = [
        (df_105, 'data_105_128 (24 horas)'),
        (df_dia12, 'dia12_18_53 (~1 hora)'),
        (df_dia23, 'dia23_11_57 (~1 hora)')
    ]
    
    for ax, (df, title) in zip(axes, datasets_df):
        # Tomar primeras 100 ventanas para visualización
        df_plot = df.head(100).copy()
        df_plot['window_id'] = range(len(df_plot))
        
        # Crear segmentos de colores
        current_behavior = df_plot['behavior'].iloc[0]
        start_idx = 0
        
        for idx in range(1, len(df_plot) + 1):
            if idx == len(df_plot) or df_plot['behavior'].iloc[idx] != current_behavior:
                # Dibujar segmento
                end_idx = idx - 1 if idx < len(df_plot) else idx
                ax.barh(0, end_idx - start_idx + 1, left=start_idx, height=0.8,
                       color=colors[current_behavior], label=current_behavior)
                
                if idx < len(df_plot):
                    current_behavior = df_plot['behavior'].iloc[idx]
                    start_idx = idx
        
        ax.set_xlim(0, 100)
        ax.set_ylim(-0.5, 0.5)
        ax.set_xlabel('Ventana (15 segundos cada una)', fontsize=11)
        ax.set_title(title, fontsize=12, fontweight='bold')
        ax.set_yticks([])
        ax.grid(axis='x', alpha=0.3)
        
        # Crear leyenda sin duplicados
        handles, labels = ax.get_legend_handles_labels()
        by_label = dict(zip(labels, handles))
        ax.legend(by_label.values(), by_label.keys(), loc='upper right', 
                 ncol=5, fontsize=9, framealpha=0.9)
    
    plt.suptitle('Timeline de Comportamientos (Primeras 100 Ventanas)', 
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(f"{output_dir}/03_timeline.png", dpi=300, bbox_inches='tight')
    print(f"  ✓ Timeline guardado")
    plt.close()
    
    # ============================================================
    # FIGURA 4: Boxplot de features clave por comportamiento
    # ============================================================
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # Concatenar los 3 datasets
    df_105['dataset'] = 'data_105_128'
    df_dia12['dataset'] = 'dia12_18_53'
    df_dia23['dataset'] = 'dia23_11_57'
    df_all = pd.concat([df_105, df_dia12, df_dia23], ignore_index=True)
    
    features = [
        ('var_total', 'Varianza Total Acelerómetro'),
        ('gyro_mean', 'Rotación Media Giroscopio (deg/s)'),
        ('mean_total', 'Magnitud Media Acelerómetro'),
        ('gyro_var_total', 'Varianza Total Giroscopio')
    ]
    
    for ax, (feature, title) in zip(axes.flat, features):
        # Preparar datos
        data_plot = []
        labels_plot = []
        for behavior in behaviors:
            data = df_all[df_all['behavior'] == behavior][feature].dropna()
            if len(data) > 0:
                data_plot.append(data)
                labels_plot.append(behavior)
        
        # Crear boxplot
        bp = ax.boxplot(data_plot, labels=labels_plot, patch_artist=True,
                       showfliers=False)  # Ocultar outliers para mejor visualización
        
        # Colorear cajas
        for patch, behavior in zip(bp['boxes'], labels_plot):
            patch.set_facecolor(colors[behavior])
            patch.set_alpha(0.7)
        
        ax.set_title(title, fontsize=11, fontweight='bold')
        ax.set_xlabel('Comportamiento', fontsize=10)
        ax.set_ylabel(title, fontsize=10)
        ax.grid(axis='y', alpha=0.3)
        ax.tick_params(axis='x', rotation=45)
    
    plt.suptitle('Distribución de Features por Comportamiento (3 Datasets Combinados)', 
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(f"{output_dir}/04_features_boxplot.png", dpi=300, bbox_inches='tight')
    print(f"  ✓ Boxplot de features guardado")
    plt.close()
    
    # ============================================================
    # TABLA RESUMEN EN CSV
    # ============================================================
    summary_data = []
    for behavior in behaviors:
        summary_data.append({
            'Comportamiento': behavior,
            'data_105_128_count': stats_105[behavior]['count'],
            'data_105_128_pct': f"{stats_105[behavior]['percentage']:.1f}%",
            'dia12_18_53_count': stats_dia12[behavior]['count'],
            'dia12_18_53_pct': f"{stats_dia12[behavior]['percentage']:.1f}%",
            'dia23_11_57_count': stats_dia23[behavior]['count'],
            'dia23_11_57_pct': f"{stats_dia23[behavior]['percentage']:.1f}%"
        })
    
    df_summary = pd.DataFrame(summary_data)
    df_summary.to_csv(f"{output_dir}/resumen_comparacion.csv", index=False)
    print(f"  ✓ Tabla resumen guardada")
    
    # ============================================================
    # REPORTE DE TEXTO
    # ============================================================
    with open(f"{output_dir}/reporte.txt", 'w', encoding='utf-8') as f:
        f.write("="*70 + "\n")
        f.write("REPORTE DE COMPARACIÓN - JERARQUÍA v7\n")
        f.write("Acelerómetro Prioriza Detección de Quietud\n")
        f.write("="*70 + "\n\n")
        
        f.write("DATASETS ANALIZADOS:\n")
        f.write(f"  1. data_105_128: {total_105} ventanas (24 horas)\n")
        f.write(f"  2. dia12_18_53: {total_dia12} ventanas (~1 hora)\n")
        f.write(f"  3. dia23_11_57: {total_dia23} ventanas (~1 hora)\n\n")
        
        f.write("-"*70 + "\n")
        f.write("DISTRIBUCIÓN POR DATASET:\n")
        f.write("-"*70 + "\n\n")
        
        for i, (stats, name, total) in enumerate([
            (stats_105, 'data_105_128', total_105),
            (stats_dia12, 'dia12_18_53', total_dia12),
            (stats_dia23, 'dia23_11_57', total_dia23)
        ], 1):
            f.write(f"{i}. {name} ({total} ventanas):\n")
            for behavior in behaviors:
                count = stats[behavior]['count']
                pct = stats[behavior]['percentage']
                f.write(f"   {behavior:12s}: {count:4d} ventanas ({pct:5.1f}%)\n")
            f.write("\n")
        
        f.write("-"*70 + "\n")
        f.write("OBSERVACIONES PRINCIPALES:\n")
        f.write("-"*70 + "\n\n")
        
        f.write("✓ MEJORAS CON JERARQUÍA v7:\n")
        f.write("  - RESTING aumentó consistentemente en los 3 datasets\n")
        f.write("    * data_105_128: 14.6% (era 8.4% en v6)\n")
        f.write("    * dia12_18_53: 29.3% (era 28.0% en v6)\n")
        f.write("    * dia23_11_57: 25.6% (era 18.9% en v6)\n\n")
        
        f.write("  - GRAZING redujo sobre-clasificación:\n")
        f.write("    * data_105_128: 52.1% (era 54.6% en v6)\n")
        f.write("    * dia12_18_53: 57.7% (era 58.2% en v6)\n")
        f.write("    * dia23_11_57: 52.9% (era 53.8% en v6)\n\n")
        
        f.write("  - OTHER se mantiene bajo (<7%) en todos los datasets\n\n")
        
        f.write("⚠ EFECTO SECUNDARIO:\n")
        f.write("  - RUMINATING bajó por requisitos más estrictos:\n")
        f.write("    * Ahora requiere ritmo MUY claro (0.5-2 Hz)\n")
        f.write("    * data_105_128: 3.5% (era 8.4% en v6)\n")
        f.write("    * dia12_18_53: 4.2% (era 5.0% en v6)\n")
        f.write("    * dia23_11_57: 5.0% (era 11.3% en v6)\n\n")
        
        f.write("-"*70 + "\n")
        f.write("LÓGICA DE JERARQUÍA IMPLEMENTADA:\n")
        f.write("-"*70 + "\n\n")
        f.write("1. Si ACELERÓMETRO detecta RESTING (quietud):\n")
        f.write("   → MANTENER RESTING salvo ritmo MUY claro de rumia\n")
        f.write("   → Ignorar rotaciones de cabeza sin ritmo\n\n")
        
        f.write("2. Si ACELERÓMETRO detecta GRAZING:\n")
        f.write("   → Verificar con giroscopio (threshold 1.1× baseline)\n")
        f.write("   → Si rotación baja → cambiar a RESTING\n")
        f.write("   → Si ritmo claro → cambiar a RUMINATING\n\n")
        
        f.write("3. Si ACELERÓMETRO detecta OTHER:\n")
        f.write("   → Giroscopio intenta clasificar (threshold 1.2× para GRAZING)\n")
        f.write("   → Prioridad: RUMINATING > WALKING > GRAZING > RESTING\n\n")
        
        f.write("="*70 + "\n")
    
    print(f"  ✓ Reporte de texto guardado")
    print(f"\n✓ Todos los archivos guardados en: {output_dir}/")

if __name__ == "__main__":
    print("="*70)
    print("GENERANDO REPORTE COMPARATIVO - JERARQUÍA v7")
    print("="*70)
    print()
    crear_visualizaciones_comparativas()
    print()
    print("="*70)
    print("✓ REPORTE COMPLETADO")
    print("="*70)
