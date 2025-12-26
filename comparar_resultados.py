"""
Comparación de Resultados
=========================

Compara clasificaciones entre diferentes versiones del algoritmo.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import sys


def comparar_clasificaciones(file1: str, file2: str, 
                             label1: str = "Versión 1", 
                             label2: str = "Versión 2",
                             output_dir: str = "results/comparacion"):
    """
    Compara dos archivos de resultados y genera visualizaciones.
    """
    print("\n" + "="*70)
    print("COMPARACIÓN DE CLASIFICACIONES")
    print("="*70)
    
    # Cargar datos
    print(f"\n[1/4] Cargando datos...")
    df1 = pd.read_csv(file1)
    df2 = pd.read_csv(file2)
    
    print(f"  ✓ {label1}: {len(df1)} ventanas")
    print(f"  ✓ {label2}: {len(df2)} ventanas")
    
    if len(df1) != len(df2):
        print(f"  ⚠️  Advertencia: Número diferente de ventanas")
    
    # Obtener comportamientos
    behaviors1 = df1['behavior'].value_counts()
    behaviors2 = df2['behavior'].value_counts()
    
    print(f"\n[2/4] Calculando diferencias...")
    
    # Crear comparación
    all_behaviors = sorted(set(behaviors1.index) | set(behaviors2.index))
    comparison = []
    
    for behavior in all_behaviors:
        count1 = behaviors1.get(behavior, 0)
        count2 = behaviors2.get(behavior, 0)
        pct1 = (count1 / len(df1)) * 100
        pct2 = (count2 / len(df2)) * 100
        
        comparison.append({
            'Comportamiento': behavior,
            f'{label1}_count': count1,
            f'{label1}_pct': pct1,
            f'{label2}_count': count2,
            f'{label2}_pct': pct2,
            'Diferencia_count': count2 - count1,
            'Diferencia_pct': pct2 - pct1
        })
    
    df_comparison = pd.DataFrame(comparison)
    
    # Imprimir tabla
    print("\n" + "="*70)
    print("TABLA DE COMPARACIÓN")
    print("="*70)
    print(f"\n{'Comportamiento':<15} {label1:>12} {label2:>12} {'Diferencia':>12}")
    print("-" * 70)
    
    for _, row in df_comparison.iterrows():
        behavior = row['Comportamiento']
        v1_str = f"{row[f'{label1}_count']:.0f} ({row[f'{label1}_pct']:.1f}%)"
        v2_str = f"{row[f'{label2}_count']:.0f} ({row[f'{label2}_pct']:.1f}%)"
        diff = row['Diferencia_pct']
        diff_str = f"{diff:+.1f}%"
        
        print(f"{behavior:<15} {v1_str:>12} {v2_str:>12} {diff_str:>12}")
    
    print("="*70 + "\n")
    
    # Visualizaciones
    print(f"[3/4] Generando visualizaciones...")
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Configurar estilo
    sns.set_style("whitegrid")
    colors = {
        'RESTING': '#3498db',
        'RUMINATING': '#9b59b6',
        'GRAZING': '#2ecc71',
        'WALKING': '#e74c3c',
        'OTHER': '#95a5a6'
    }
    
    # ===================================================================
    # GRÁFICO 1: Barras comparativas
    # ===================================================================
    fig, ax = plt.subplots(figsize=(12, 6))
    
    x = range(len(all_behaviors))
    width = 0.35
    
    pct1 = [df_comparison[df_comparison['Comportamiento'] == b][f'{label1}_pct'].values[0] 
            for b in all_behaviors]
    pct2 = [df_comparison[df_comparison['Comportamiento'] == b][f'{label2}_pct'].values[0] 
            for b in all_behaviors]
    
    bars1 = ax.bar([i - width/2 for i in x], pct1, width, 
                   label=label1, alpha=0.8, color='steelblue')
    bars2 = ax.bar([i + width/2 for i in x], pct2, width, 
                   label=label2, alpha=0.8, color='coral')
    
    ax.set_xlabel('Comportamiento', fontsize=12, fontweight='bold')
    ax.set_ylabel('Porcentaje (%)', fontsize=12, fontweight='bold')
    ax.set_title(f'Comparación: {label1} vs {label2}', 
                 fontsize=14, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(all_behaviors, rotation=45, ha='right')
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')
    
    # Agregar valores sobre las barras
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.1f}%',
                       ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_path / 'comparacion_barras.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  ✓ Gráfico de barras guardado")
    
    # ===================================================================
    # GRÁFICO 2: Pie charts lado a lado
    # ===================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # Pie 1
    pie_colors1 = [colors.get(b, 'gray') for b in behaviors1.index]
    ax1.pie(behaviors1.values, labels=behaviors1.index, autopct='%1.1f%%',
           colors=pie_colors1, startangle=90)
    ax1.set_title(f'{label1}\n({len(df1)} ventanas)', 
                  fontsize=12, fontweight='bold')
    
    # Pie 2
    pie_colors2 = [colors.get(b, 'gray') for b in behaviors2.index]
    ax2.pie(behaviors2.values, labels=behaviors2.index, autopct='%1.1f%%',
           colors=pie_colors2, startangle=90)
    ax2.set_title(f'{label2}\n({len(df2)} ventanas)', 
                  fontsize=12, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(output_path / 'comparacion_pies.png', dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  ✓ Gráficos circulares guardados")
    
    # ===================================================================
    # GRÁFICO 3: Matriz de cambios (si tienen mismo tamaño)
    # ===================================================================
    if len(df1) == len(df2):
        # Crear matriz de transición
        from sklearn.metrics import confusion_matrix
        
        cm = confusion_matrix(df1['behavior'], df2['behavior'], 
                             labels=all_behaviors)
        
        fig, ax = plt.subplots(figsize=(10, 8))
        
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                   xticklabels=all_behaviors, 
                   yticklabels=all_behaviors,
                   ax=ax, cbar_kws={'label': 'Número de ventanas'})
        
        ax.set_xlabel(f'{label2} (Nuevo)', fontsize=12, fontweight='bold')
        ax.set_ylabel(f'{label1} (Original)', fontsize=12, fontweight='bold')
        ax.set_title('Matriz de Cambios de Clasificación', 
                     fontsize=14, fontweight='bold', pad=20)
        
        plt.tight_layout()
        plt.savefig(output_path / 'comparacion_matriz.png', dpi=300, bbox_inches='tight')
        plt.close()
        print(f"  ✓ Matriz de cambios guardada")
    
    # Guardar tabla CSV
    print(f"\n[4/4] Guardando tabla de comparación...")
    df_comparison.to_csv(output_path / 'comparacion_tabla.csv', index=False)
    print(f"  ✓ Tabla guardada: {output_path / 'comparacion_tabla.csv'}")
    
    print("\n" + "="*70)
    print("✓ COMPARACIÓN COMPLETADA")
    print(f"Archivos guardados en: {output_dir}/")
    print("="*70 + "\n")
    
    return df_comparison


if __name__ == "__main__":
    # Comparación: dia12_18_53 con y sin giroscopio
    comparar_clasificaciones(
        file1="results/dia12_18_53_v5/dia12_18_53_fixed_results.csv",
        file2="results/dia12_18_53_gyro_fixed_results.csv",
        label1="Sin Gyro (v5)",
        label2="Con Gyro",
        output_dir="results/comparacion_dia12_gyro"
    )
