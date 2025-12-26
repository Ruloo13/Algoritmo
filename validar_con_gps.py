"""
Validación GPS de Comportamientos
==================================

Compara comportamientos clasificados con datos de movimiento GPS
para validar la precisión del algoritmo.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Tuple
import warnings
warnings.filterwarnings('ignore')


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calcula distancia en metros entre dos puntos GPS usando fórmula Haversine.
    
    Parámetros:
    -----------
    lat1, lon1 : float
        Latitud y longitud del punto 1 (en grados decimales)
    lat2, lon2 : float
        Latitud y longitud del punto 2 (en grados decimales)
    
    Retorna:
    --------
    float
        Distancia en metros
    """
    # Radio de la Tierra en metros
    R = 6371000
    
    # Convertir grados a radianes
    lat1_rad = np.radians(lat1)
    lat2_rad = np.radians(lat2)
    dlat = np.radians(lat2 - lat1)
    dlon = np.radians(lon2 - lon1)
    
    # Fórmula Haversine
    a = np.sin(dlat/2)**2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon/2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
    distance = R * c
    
    return distance


def calcular_velocidad_gps(gps_df: pd.DataFrame, window_seconds: float = 15.0) -> pd.DataFrame:
    """
    Calcula velocidad instantánea desde datos GPS.
    
    Estrategia:
    - Agrupa muestras GPS en ventanas de tiempo
    - Calcula distancia total recorrida en cada ventana
    - Velocidad = distancia / tiempo
    
    Parámetros:
    -----------
    gps_df : pd.DataFrame
        DataFrame con columnas: timestamp, latitude, longitude
    window_seconds : float
        Tamaño de ventana temporal en segundos (debe coincidir con clasificación)
    
    Retorna:
    --------
    pd.DataFrame
        DataFrame con: window_start, window_end, distance_m, speed_m_s, n_samples
    """
    print("Calculando velocidades desde GPS...")
    
    # Ordenar por timestamp
    gps_df = gps_df.sort_values('timestamp').reset_index(drop=True)
    
    # Crear ventanas temporales
    min_time = gps_df['timestamp'].min()
    max_time = gps_df['timestamp'].max()
    
    window_edges = np.arange(min_time, max_time + window_seconds, window_seconds)
    
    results = []
    
    for i in range(len(window_edges) - 1):
        window_start = window_edges[i]
        window_end = window_edges[i + 1]
        
        # Filtrar muestras GPS en esta ventana
        mask = (gps_df['timestamp'] >= window_start) & (gps_df['timestamp'] < window_end)
        window_gps = gps_df[mask]
        
        if len(window_gps) < 2:
            # No hay suficientes muestras GPS
            results.append({
                'window_start': window_start,
                'window_end': window_end,
                'window_center': (window_start + window_end) / 2,
                'distance_m': 0.0,
                'speed_m_s': 0.0,
                'speed_km_h': 0.0,
                'n_samples': len(window_gps),
                'lat_mean': np.nan,
                'lon_mean': np.nan
            })
            continue
        
        # Calcular distancia total recorrida
        total_distance = 0.0
        for j in range(len(window_gps) - 1):
            lat1 = window_gps.iloc[j]['latitude']
            lon1 = window_gps.iloc[j]['longitude']
            lat2 = window_gps.iloc[j + 1]['latitude']
            lon2 = window_gps.iloc[j + 1]['longitude']
            
            dist = haversine_distance(lat1, lon1, lat2, lon2)
            total_distance += dist
        
        # Calcular velocidad
        time_elapsed = window_end - window_start
        speed_m_s = total_distance / time_elapsed if time_elapsed > 0 else 0.0
        speed_km_h = speed_m_s * 3.6
        
        results.append({
            'window_start': window_start,
            'window_end': window_end,
            'window_center': (window_start + window_end) / 2,
            'distance_m': total_distance,
            'speed_m_s': speed_m_s,
            'speed_km_h': speed_km_h,
            'n_samples': len(window_gps),
            'lat_mean': window_gps['latitude'].mean(),
            'lon_mean': window_gps['longitude'].mean()
        })
    
    df_velocidades = pd.DataFrame(results)
    print(f"✓ {len(df_velocidades)} ventanas procesadas")
    
    return df_velocidades


def correlacionar_gps_comportamiento(results_df: pd.DataFrame, 
                                     gps_velocity_df: pd.DataFrame,
                                     tolerance_seconds: float = 1.0) -> pd.DataFrame:
    """
    Correlaciona clasificación de comportamientos con velocidades GPS.
    
    Parámetros:
    -----------
    results_df : pd.DataFrame
        Resultados de clasificación con columna: timestamp (centro de ventana)
    gps_velocity_df : pd.DataFrame
        Velocidades GPS con columnas: window_center, speed_m_s, speed_km_h, distance_m
    tolerance_seconds : float
        Tolerancia temporal para matching (segundos)
    
    Retorna:
    --------
    pd.DataFrame
        DataFrame combinado con comportamiento + velocidad GPS
    """
    print("\nCorrelacionando comportamientos con GPS...")
    
    # Renombrar timestamp a window_center para merge
    results_df_copy = results_df.copy()
    if 'timestamp' in results_df_copy.columns:
        # Convertir timestamp string a float si es necesario
        if results_df_copy['timestamp'].dtype == 'object':
            results_df_copy['window_center'] = pd.to_datetime(results_df_copy['timestamp']).astype('int64') / 1e9
        else:
            results_df_copy['window_center'] = results_df_copy['timestamp'].astype(float)
    
    # Merge por timestamp más cercano
    merged = pd.merge_asof(
        results_df_copy.sort_values('window_center'),
        gps_velocity_df.sort_values('window_center'),
        on='window_center',
        direction='nearest',
        tolerance=tolerance_seconds,
        suffixes=('', '_gps')
    )
    
    # Eliminar filas sin match GPS
    before_drop = len(merged)
    merged = merged.dropna(subset=['speed_m_s'])
    after_drop = len(merged)
    
    print(f"✓ {after_drop}/{before_drop} ventanas correlacionadas con GPS")
    
    return merged


def generar_estadisticas_validacion(df: pd.DataFrame) -> dict:
    """
    Genera estadísticas de velocidad GPS por comportamiento clasificado.
    """
    print("\n" + "="*70)
    print("ESTADÍSTICAS DE VALIDACIÓN GPS")
    print("="*70)
    
    stats = {}
    behaviors = df['behavior'].unique()
    
    for behavior in sorted(behaviors):
        behavior_df = df[df['behavior'] == behavior]
        
        if len(behavior_df) == 0:
            continue
        
        stats[behavior] = {
            'count': len(behavior_df),
            'speed_mean_m_s': behavior_df['speed_m_s'].mean(),
            'speed_median_m_s': behavior_df['speed_m_s'].median(),
            'speed_std_m_s': behavior_df['speed_m_s'].std(),
            'speed_max_m_s': behavior_df['speed_m_s'].max(),
            'speed_mean_km_h': behavior_df['speed_km_h'].mean(),
            'distance_total_m': behavior_df['distance_m'].sum()
        }
        
        print(f"\n{behavior}:")
        print(f"  Ventanas: {stats[behavior]['count']}")
        print(f"  Velocidad media: {stats[behavior]['speed_mean_m_s']:.3f} m/s ({stats[behavior]['speed_mean_km_h']:.3f} km/h)")
        print(f"  Velocidad mediana: {stats[behavior]['speed_median_m_s']:.3f} m/s")
        print(f"  Velocidad máxima: {stats[behavior]['speed_max_m_s']:.3f} m/s")
        print(f"  Distancia total: {stats[behavior]['distance_total_m']:.1f} m")
    
    print("="*70 + "\n")
    
    return stats


def plot_velocidad_por_comportamiento(df: pd.DataFrame, output_dir: str):
    """
    Genera visualizaciones de velocidad GPS vs comportamiento.
    """
    print("Generando visualizaciones...")
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Configurar estilo
    sns.set_style("whitegrid")
    colors = {
        'RESTING': '#3498db',     # Azul
        'RUMINATING': '#9b59b6',  # Violeta
        'GRAZING': '#2ecc71',     # Verde
        'WALKING': '#e74c3c',     # Rojo
        'OTHER': '#95a5a6'        # Gris
    }
    
    # ===================================================================
    # GRÁFICO 1: Boxplot de velocidades por comportamiento
    # ===================================================================
    fig, ax = plt.subplots(figsize=(12, 6))
    
    behavior_order = ['RESTING', 'RUMINATING', 'GRAZING', 'WALKING', 'OTHER']
    behavior_order = [b for b in behavior_order if b in df['behavior'].unique()]
    
    sns.boxplot(data=df, x='behavior', y='speed_m_s', order=behavior_order, 
                palette=colors, ax=ax)
    
    ax.set_xlabel('Comportamiento', fontsize=12, fontweight='bold')
    ax.set_ylabel('Velocidad GPS (m/s)', fontsize=12, fontweight='bold')
    ax.set_title('Distribución de Velocidad GPS por Comportamiento Clasificado', 
                 fontsize=14, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path / 'gps_validacion_boxplot.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  ✓ Boxplot guardado")
    
    # ===================================================================
    # GRÁFICO 2: Histograma de velocidades por comportamiento
    # ===================================================================
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    axes = axes.flatten()
    
    for idx, behavior in enumerate(behavior_order[:4]):
        if behavior not in df['behavior'].unique():
            continue
        
        behavior_data = df[df['behavior'] == behavior]['speed_m_s']
        
        axes[idx].hist(behavior_data, bins=50, color=colors.get(behavior, 'gray'), 
                      alpha=0.7, edgecolor='black')
        axes[idx].axvline(behavior_data.mean(), color='red', linestyle='--', 
                         linewidth=2, label=f'Media: {behavior_data.mean():.3f} m/s')
        axes[idx].axvline(behavior_data.median(), color='orange', linestyle='--', 
                         linewidth=2, label=f'Mediana: {behavior_data.median():.3f} m/s')
        
        axes[idx].set_xlabel('Velocidad GPS (m/s)', fontsize=10)
        axes[idx].set_ylabel('Frecuencia', fontsize=10)
        axes[idx].set_title(f'{behavior} (n={len(behavior_data)})', 
                           fontsize=12, fontweight='bold')
        axes[idx].legend()
        axes[idx].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path / 'gps_validacion_histogramas.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  ✓ Histogramas guardados")
    
    # ===================================================================
    # GRÁFICO 3: Timeline de velocidad GPS coloreado por comportamiento
    # ===================================================================
    fig, ax = plt.subplots(figsize=(16, 6))
    
    for behavior in behavior_order:
        if behavior not in df['behavior'].unique():
            continue
        behavior_df = df[df['behavior'] == behavior]
        ax.scatter(behavior_df['window_center'], behavior_df['speed_m_s'], 
                  c=colors.get(behavior, 'gray'), label=behavior, alpha=0.6, s=10)
    
    ax.set_xlabel('Tiempo (timestamp)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Velocidad GPS (m/s)', fontsize=12, fontweight='bold')
    ax.set_title('Timeline de Velocidad GPS Coloreado por Comportamiento', 
                 fontsize=14, fontweight='bold', pad=20)
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path / 'gps_validacion_timeline.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  ✓ Timeline guardado")
    
    # ===================================================================
    # GRÁFICO 4: Mapa de trayectoria GPS coloreado por comportamiento
    # ===================================================================
    fig, ax = plt.subplots(figsize=(12, 12))
    
    for behavior in behavior_order:
        if behavior not in df['behavior'].unique():
            continue
        behavior_df = df[df['behavior'] == behavior]
        ax.scatter(behavior_df['lon_mean'], behavior_df['lat_mean'], 
                  c=colors.get(behavior, 'gray'), label=behavior, alpha=0.6, s=20)
    
    ax.set_xlabel('Longitud', fontsize=12, fontweight='bold')
    ax.set_ylabel('Latitud', fontsize=12, fontweight='bold')
    ax.set_title('Mapa de Trayectoria GPS Coloreado por Comportamiento', 
                 fontsize=14, fontweight='bold', pad=20)
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)
    ax.set_aspect('equal')
    
    plt.tight_layout()
    plt.savefig(output_path / 'gps_validacion_mapa.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  ✓ Mapa guardado")
    
    print(f"\n✓ Visualizaciones guardadas en: {output_dir}/")


def validar_con_gps(results_file: str, gps_file: str, output_dir: str):
    """
    Pipeline completo de validación GPS.
    """
    print("\n" + "="*70)
    print("VALIDACIÓN DE COMPORTAMIENTOS CON GPS")
    print("="*70)
    
    # Cargar datos
    print(f"\n[1/5] Cargando datos...")
    results_df = pd.read_csv(results_file)
    gps_df = pd.read_csv(gps_file)
    print(f"  ✓ Clasificaciones: {len(results_df)} ventanas")
    print(f"  ✓ Datos GPS: {len(gps_df):,} muestras")
    
    # Calcular velocidades GPS
    print(f"\n[2/5] Calculando velocidades GPS...")
    gps_velocity_df = calcular_velocidad_gps(gps_df, window_seconds=15.0)
    
    # Correlacionar
    print(f"\n[3/5] Correlacionando con comportamientos...")
    df_merged = correlacionar_gps_comportamiento(results_df, gps_velocity_df)
    
    # Estadísticas
    print(f"\n[4/5] Generando estadísticas...")
    stats = generar_estadisticas_validacion(df_merged)
    
    # Visualizaciones
    print(f"\n[5/5] Generando visualizaciones...")
    plot_velocidad_por_comportamiento(df_merged, output_dir)
    
    # Guardar datos correlacionados
    output_path = Path(output_dir)
    merged_file = output_path / 'datos_correlacionados_gps.csv'
    df_merged.to_csv(merged_file, index=False)
    print(f"\n✓ Datos correlacionados guardados: {merged_file}")
    
    print("\n" + "="*70)
    print("✓ VALIDACIÓN GPS COMPLETADA")
    print("="*70 + "\n")
    
    return df_merged, stats


if __name__ == "__main__":
    # Configuración
    RESULTS_FILE = "results/data_105_128_gyro_consolidated_results.csv"
    GPS_FILE = "data/raw/data_gps/data_105_128_gps.csv"
    OUTPUT_DIR = "results/validacion_gps"
    
    # Ejecutar validación
    df_validacion, stats = validar_con_gps(RESULTS_FILE, GPS_FILE, OUTPUT_DIR)
