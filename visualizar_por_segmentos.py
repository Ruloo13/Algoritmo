"""
Generar visualizaciones por segmentos de 2 horas
================================================

Divide los datos en segmentos de 2 horas y genera gráficos separados
para cada segmento para mejor visualización.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pathlib import Path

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


def dividir_por_segmentos(csv_raw_path, csv_results_path, output_dir, horas_por_segmento=2, window_size=256):
    """
    Divide los datos en segmentos y genera gráficos para cada uno.
    """
    print("="*70)
    print("VISUALIZACIÓN POR SEGMENTOS DE 2 HORAS")
    print("="*70)
    
    # Cargar datos
    print("\n[1/4] Cargando datos...")
    df_raw = pd.read_csv(csv_raw_path)
    df_results = pd.read_csv(csv_results_path)
    
    # Convertir a numérico
    for col in ['accel_x', 'accel_y', 'accel_z']:
        df_raw[col] = pd.to_numeric(df_raw[col], errors='coerce')
    
    print(f"✓ Datos cargados: {len(df_raw):,} muestras, {len(df_results):,} ventanas")
    
    # Calcular segmentos
    sample_rate = 50
    samples_per_segment = int(horas_por_segmento * 3600 * sample_rate)
    windows_per_segment = samples_per_segment // window_size
    
    total_segments = int(np.ceil(len(df_raw) / samples_per_segment))
    
    print(f"\n[2/4] Dividiendo en segmentos...")
    print(f"  Duración por segmento: {horas_por_segmento} horas")
    print(f"  Muestras por segmento: {samples_per_segment:,}")
    print(f"  Ventanas por segmento: {windows_per_segment:,}")
    print(f"  Total de segmentos: {total_segments}")
    
    # Crear directorio de salida
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Asignar comportamientos a muestras
    print(f"\n[3/4] Asignando comportamientos...")
    df_raw['behavior'] = 'OTHER'
    
    for idx, row in df_results.iterrows():
        start_idx = idx * window_size
        end_idx = start_idx + window_size
        
        if end_idx <= len(df_raw):
            df_raw.loc[start_idx:end_idx-1, 'behavior'] = row['behavior']
    
    print(f"✓ Comportamientos asignados")
    
    # Generar gráfico por cada segmento
    print(f"\n[4/4] Generando gráficos por segmento...")
    
    for seg in range(total_segments):
        start_sample = seg * samples_per_segment
        end_sample = min((seg + 1) * samples_per_segment, len(df_raw))
        
        df_segment = df_raw.iloc[start_sample:end_sample].copy()
        
        if len(df_segment) == 0:
            continue
        
        print(f"\n  Segmento {seg+1}/{total_segments}:")
        print(f"    Muestras: {start_sample:,} - {end_sample:,} ({len(df_segment):,} total)")
        
        # Contar comportamientos en este segmento
        behavior_counts = df_segment['behavior'].value_counts()
        print(f"    Comportamientos:")
        for behavior, count in behavior_counts.items():
            pct = (count / len(df_segment)) * 100
            print(f"      {BEHAVIOR_NAMES_ES[behavior]:12s}: {pct:5.1f}%")
        
        # Generar gráfico
        fig, axes = plt.subplots(3, 1, figsize=(16, 10), sharex=True)
        
        indices = np.arange(len(df_segment))
        
        ejes = [
            ('accel_x', 'Eje X', axes[0]),
            ('accel_y', 'Eje Y', axes[1]),
            ('accel_z', 'Eje Z', axes[2])
        ]
        
        # Graficar cada eje
        for col, titulo, ax in ejes:
            behaviors = df_segment['behavior'].unique()
            
            for behavior in behaviors:
                mask = df_segment['behavior'] == behavior
                idx_mask = np.where(mask.values)[0]
                
                if len(idx_mask) > 0:
                    # Encontrar segmentos continuos
                    segmentos = np.split(idx_mask, np.where(np.diff(idx_mask) != 1)[0] + 1)
                    
                    for segmento in segmentos:
                        if len(segmento) > 0:
                            ax.plot(
                                segmento,
                                df_segment[col].iloc[segmento],
                                color=BEHAVIOR_COLORS[behavior],
                                linewidth=0.8,
                                alpha=0.8
                            )
            
            ax.set_ylabel(f'{titulo}\n(miliG)', fontsize=11, fontweight='bold')
            ax.grid(True, alpha=0.3, linestyle='--')
            ax.set_xlim(0, len(df_segment)-1)
            
            # Configurar ticks con timestamps
            n_ticks = 10
            tick_positions = np.linspace(0, len(df_segment)-1, n_ticks, dtype=int)
            tick_labels = [df_segment['timestamp'].iloc[i] for i in tick_positions]
            ax.set_xticks(tick_positions)
            ax.set_xticklabels(tick_labels, rotation=45, ha='right', fontsize=9)
        
        axes[2].set_xlabel('Tiempo (HH:MM:SS)', fontsize=12, fontweight='bold')
        
        # Título
        timestamp_inicio = df_segment['timestamp'].iloc[0]
        timestamp_fin = df_segment['timestamp'].iloc[-1]
        fig.suptitle(f'Segmento {seg+1}/{total_segments} - {timestamp_inicio} a {timestamp_fin}',
                     fontsize=14, fontweight='bold', y=0.995)
        
        # Leyenda
        legend_elements = [
            mpatches.Patch(color=BEHAVIOR_COLORS[b], label=BEHAVIOR_NAMES_ES[b])
            for b in ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']
        ]
        axes[0].legend(handles=legend_elements, loc='upper right', ncol=5, 
                       framealpha=0.9, fontsize=10)
        
        plt.tight_layout()
        
        # Guardar
        output_file = output_path / f'segmento_{seg+1:02d}_acelerometro.png'
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"    ✓ Guardado: {output_file.name}")
        
        plt.close()
    
    print("\n" + "="*70)
    print("✓ VISUALIZACIÓN COMPLETADA")
    print("="*70)
    print(f"\n📁 Gráficos guardados en: {output_dir}/")
    print(f"  Total de segmentos: {total_segments}")


if __name__ == '__main__':
    dividir_por_segmentos(
        csv_raw_path='data/raw/csv_filtered/data_consolidated.csv',
        csv_results_path='results/data_consolidado/data_consolidated_results.csv',
        output_dir='results/data_consolidado/plots_segmentos',
        horas_por_segmento=2
    )
