"""
Visualización de Resultados de Clasificación
=============================================

Muestra gráficos de:
1. Señales de acelerómetro (3 ejes) coloreadas por comportamiento
2. Timeline de comportamientos detectados
3. Distribución temporal de comportamientos
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path
import sys

# Colores para cada comportamiento
BEHAVIOR_COLORS = {
    'RESTING': '#3498db',      # Azul
    'RUMINATING': '#9b59b6',   # Morado
    'GRAZING': '#2ecc71',      # Verde
    'WALKING': '#e74c3c',      # Rojo
    'OTHER': '#95a5a6'         # Gris
}

BEHAVIOR_NAMES_ES = {
    'RESTING': 'Reposo',
    'RUMINATING': 'Rumiando',
    'GRAZING': 'Pastoreando',
    'WALKING': 'Caminando',
    'OTHER': 'Otro'
}


def cargar_datos(csv_raw_path, csv_results_path):
    """
    Carga datos crudos y resultados de clasificación.
    """
    # Datos crudos
    df_raw = pd.read_csv(csv_raw_path)
    
    # Convertir a numérico
    for col in ['accel_x', 'accel_y', 'accel_z']:
        df_raw[col] = pd.to_numeric(df_raw[col], errors='coerce')
    
    # Resultados
    df_results = pd.read_csv(csv_results_path)
    
    return df_raw, df_results


def asignar_comportamiento_a_muestras(df_raw, df_results, window_size=256):
    """
    Asigna el comportamiento clasificado a cada muestra individual.
    """
    # Crear columna de comportamiento
    df_raw['behavior'] = 'OTHER'
    df_raw['window'] = -1
    
    # Asignar comportamiento según ventana
    for idx, row in df_results.iterrows():
        start_idx = idx * window_size
        end_idx = start_idx + window_size
        
        if end_idx <= len(df_raw):
            df_raw.loc[start_idx:end_idx-1, 'behavior'] = row['behavior']
            df_raw.loc[start_idx:end_idx-1, 'window'] = idx
    
    return df_raw


def plot_acelerometro_con_comportamientos(df_raw, output_path=None):
    """
    Gráfico de 3 ejes del acelerómetro coloreados por comportamiento.
    """
    fig, axes = plt.subplots(3, 1, figsize=(16, 10), sharex=True)
    
    # Usar timestamps reales en lugar de segundos
    timestamps = df_raw['timestamp'].values
    indices = np.arange(len(df_raw))
    
    ejes = [
        ('accel_x', 'Eje X', axes[0]),
        ('accel_y', 'Eje Y', axes[1]),
        ('accel_z', 'Eje Z', axes[2])
    ]
    
    # Graficar cada eje
    for col, titulo, ax in ejes:
        # Graficar segmentos coloreados por comportamiento
        behaviors = df_raw['behavior'].unique()
        
        for behavior in behaviors:
            mask = df_raw['behavior'] == behavior
            idx_mask = np.where(mask)[0]
            
            if len(idx_mask) > 0:
                # Encontrar segmentos continuos
                segmentos = np.split(idx_mask, np.where(np.diff(idx_mask) != 1)[0] + 1)
                
                for segmento in segmentos:
                    if len(segmento) > 0:
                        ax.plot(
                            segmento,
                            df_raw[col].iloc[segmento],
                            color=BEHAVIOR_COLORS[behavior],
                            linewidth=1.0,
                            alpha=0.8
                        )
        
        ax.set_ylabel(f'{titulo}\n(miliG)', fontsize=11, fontweight='bold')
        ax.grid(True, alpha=0.3, linestyle='--')
        ax.set_xlim(0, len(df_raw)-1)
        
        # Configurar ticks del eje X con timestamps
        # Mostrar ~10 timestamps a lo largo del eje
        n_ticks = 10
        tick_positions = np.linspace(0, len(df_raw)-1, n_ticks, dtype=int)
        tick_labels = [timestamps[i] for i in tick_positions]
        ax.set_xticks(tick_positions)
        ax.set_xticklabels(tick_labels, rotation=45, ha='right', fontsize=9)
    
    axes[2].set_xlabel('Tiempo (HH:MM:SS)', fontsize=12, fontweight='bold')
    
    # Título principal
    fig.suptitle('Señales de Acelerómetro Coloreadas por Comportamiento Detectado',
                 fontsize=14, fontweight='bold', y=0.995)
    
    # Leyenda
    legend_elements = [
        mpatches.Patch(color=BEHAVIOR_COLORS[b], label=BEHAVIOR_NAMES_ES[b])
        for b in ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']
    ]
    axes[0].legend(handles=legend_elements, loc='upper right', ncol=5, 
                   framealpha=0.9, fontsize=10)
    
    plt.tight_layout()
    
    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f"✓ Gráfico guardado: {output_path}")
    
    return fig


def plot_timeline_comportamientos(df_results, df_raw=None, window_size=256, sample_rate=50, output_path=None):
    """
    Timeline horizontal de comportamientos por ventana.
    """
    fig, ax = plt.subplots(figsize=(16, 4))
    
    # Usar índices de ventanas en lugar de tiempo
    for idx, row in df_results.iterrows():
        behavior = row['behavior']
        
        ax.barh(
            0,
            1,  # Ancho de 1 unidad por ventana
            left=idx,
            height=0.8,
            color=BEHAVIOR_COLORS[behavior],
            edgecolor='white',
            linewidth=0.5
        )
    
    # Configuración
    ax.set_ylim(-0.5, 0.5)
    ax.set_xlim(0, len(df_results))
    ax.set_yticks([])
    ax.set_title('Timeline de Comportamientos Detectados', 
                 fontsize=14, fontweight='bold', pad=20)
    
    # Si tenemos timestamps, usarlos para el eje X
    if df_raw is not None and 'timestamp' in df_raw.columns:
        timestamps = df_results['timestamp'].values
        n_ticks = min(12, len(df_results))  # Máximo 12 ticks
        tick_positions = np.linspace(0, len(df_results)-1, n_ticks, dtype=int)
        tick_labels = [timestamps[i] for i in tick_positions]
        ax.set_xticks(tick_positions)
        ax.set_xticklabels(tick_labels, rotation=45, ha='right', fontsize=9)
        ax.set_xlabel('Tiempo (HH:MM:SS)', fontsize=12, fontweight='bold')
    else:
        ax.set_xlabel('Ventana', fontsize=12, fontweight='bold')
    
    # Leyenda
    legend_elements = [
        mpatches.Patch(color=BEHAVIOR_COLORS[b], label=BEHAVIOR_NAMES_ES[b])
        for b in ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']
    ]
    ax.legend(handles=legend_elements, loc='upper center', ncol=5, 
              bbox_to_anchor=(0.5, -0.15), framealpha=0.9, fontsize=10)
    
    plt.tight_layout()
    
    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f"✓ Timeline guardado: {output_path}")
    
    return fig


def plot_distribucion_temporal(df_results, window_size=256, sample_rate=50, output_path=None):
    """
    Gráfico de barras apiladas mostrando distribución temporal.
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8))
    
    # Contar comportamientos
    behavior_counts = df_results['behavior'].value_counts()
    
    # Gráfico de torta
    colors = [BEHAVIOR_COLORS[b] for b in behavior_counts.index]
    labels = [BEHAVIOR_NAMES_ES[b] for b in behavior_counts.index]
    
    wedges, texts, autotexts = ax1.pie(
        behavior_counts.values,
        labels=labels,
        colors=colors,
        autopct='%1.1f%%',
        startangle=90,
        textprops={'fontsize': 11, 'fontweight': 'bold'}
    )
    
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontsize(10)
    
    ax1.set_title('Distribución de Comportamientos', 
                  fontsize=13, fontweight='bold', pad=15)
    
    # Gráfico de barras con duración
    duration_per_window = window_size / sample_rate
    durations = behavior_counts * duration_per_window
    
    bars = ax2.barh(
        range(len(behavior_counts)),
        durations.values,
        color=colors,
        edgecolor='white',
        linewidth=1.5
    )
    
    ax2.set_yticks(range(len(behavior_counts)))
    ax2.set_yticklabels(labels, fontsize=11)
    ax2.set_xlabel('Duración Total (segundos)', fontsize=12, fontweight='bold')
    ax2.set_title('Duración Total por Comportamiento', 
                  fontsize=13, fontweight='bold', pad=15)
    ax2.grid(axis='x', alpha=0.3, linestyle='--')
    
    # Agregar valores en las barras
    for i, (bar, duration) in enumerate(zip(bars, durations.values)):
        width = bar.get_width()
        ax2.text(
            width + 5,
            bar.get_y() + bar.get_height() / 2,
            f'{duration:.1f}s ({behavior_counts.values[i]} ventanas)',
            va='center',
            fontsize=10,
            fontweight='bold'
        )
    
    plt.tight_layout()
    
    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f"✓ Distribución guardada: {output_path}")
    
    return fig


def visualizar_completo(csv_raw_path, csv_results_path, output_dir=None):
    """
    Genera todos los gráficos de visualización.
    """
    print("="*70)
    print("VISUALIZACIÓN DE RESULTADOS")
    print("="*70)
    
    # Cargar datos
    print("\n[1/5] Cargando datos...")
    df_raw, df_results = cargar_datos(csv_raw_path, csv_results_path)
    print(f"✓ Datos cargados: {len(df_raw)} muestras, {len(df_results)} ventanas")
    
    # Asignar comportamientos a muestras
    print("\n[2/5] Asignando comportamientos a muestras individuales...")
    df_raw = asignar_comportamiento_a_muestras(df_raw, df_results)
    print(f"✓ Comportamientos asignados")
    
    # Crear directorio de salida
    if output_dir:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
    
    # Gráfico 1: Acelerómetro con comportamientos
    print("\n[3/5] Generando gráfico de acelerómetro...")
    path1 = output_dir / 'acelerometro_comportamientos.png' if output_dir else None
    fig1 = plot_acelerometro_con_comportamientos(df_raw, path1)
    
    # Gráfico 2: Timeline
    print("\n[4/5] Generando timeline de comportamientos...")
    path2 = output_dir / 'timeline_comportamientos.png' if output_dir else None
    fig2 = plot_timeline_comportamientos(df_results, df_raw, output_path=path2)
    
    # Gráfico 3: Distribución
    print("\n[5/5] Generando gráficos de distribución...")
    path3 = output_dir / 'distribucion_comportamientos.png' if output_dir else None
    fig3 = plot_distribucion_temporal(df_results, output_path=path3)
    
    print("\n" + "="*70)
    print("✓ VISUALIZACIÓN COMPLETADA")
    print("="*70)
    
    if output_dir:
        print(f"\n📁 Gráficos guardados en: {output_dir}/")
        print("  • acelerometro_comportamientos.png")
        print("  • timeline_comportamientos.png")
        print("  • distribucion_comportamientos.png")
    
    # Mostrar gráficos solo si no hay output_dir especificado
    if not output_dir:
        plt.show()
    else:
        plt.close('all')  # Cerrar todas las figuras para no bloquear
    
    return fig1, fig2, fig3


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 3:
        print("Uso: python visualizar_resultados.py <csv_raw> <csv_results> [output_dir]")
        print("\nEjemplo:")
        print("  python visualizar_resultados.py data/raw/dia23_11_57_fixed.csv results/dia23_11_57_v2/dia23_11_57_fixed_results.csv results/dia23_11_57_v2/plots")
        sys.exit(1)
    
    csv_raw = sys.argv[1]
    csv_results = sys.argv[2]
    output_dir = sys.argv[3] if len(sys.argv) > 3 else None
    
    visualizar_completo(csv_raw, csv_results, output_dir)
