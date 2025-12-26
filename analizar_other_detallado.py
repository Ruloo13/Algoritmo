"""
Análisis detallado de ventanas OTHER restantes
===============================================

Identifica patrones en las ventanas que no se pudieron clasificar
para decidir si el giroscopio puede ayudar.
"""

import pandas as pd
import numpy as np
import json

def analizar_other_detallado(csv_results, csv_raw, calibration_json):
    """
    Análisis profundo de ventanas OTHER.
    """
    print("="*70)
    print("ANÁLISIS DETALLADO: ¿QUÉ SON LAS VENTANAS OTHER?")
    print("="*70)
    
    # Cargar datos
    df_results = pd.read_csv(csv_results)
    df_raw = pd.read_csv(csv_raw)
    
    # Convertir a numérico
    for col in ['accel_x', 'accel_y', 'accel_z']:
        df_raw[col] = pd.to_numeric(df_raw[col], errors='coerce')
    
    with open(calibration_json, 'r') as f:
        calib = json.load(f)
    
    baseline_var = calib['intensity_params']['baseline_var']
    grazing_var = calib['intensity_params']['grazing_var']
    walking_var = calib['intensity_params']['walking_var']
    
    # Filtrar OTHER
    df_other = df_results[df_results['behavior'] == 'OTHER'].copy()
    
    print(f"\n📊 Total ventanas OTHER: {len(df_other)} ({len(df_other)/len(df_results)*100:.1f}%)")
    print(f"📊 Total ventanas clasificadas: {len(df_results) - len(df_other)} ({(len(df_results)-len(df_other))/len(df_results)*100:.1f}%)")
    
    if len(df_other) == 0:
        print("\n✓ ¡No hay ventanas OTHER!")
        return
    
    # Analizar cada ventana OTHER en detalle
    print("\n" + "="*70)
    print("ANÁLISIS VENTANA POR VENTANA")
    print("="*70)
    
    window_size = 256
    
    categorias = {
        'transiciones': [],
        'intermedio_bajo': [],  # Entre resting y grazing
        'intermedio_alto': [],  # Entre grazing y walking
        'erratico': [],  # Alta variabilidad sin patrón claro
        'muy_quieto': []  # Más quieto que baseline
    }
    
    for idx, row in df_other.iterrows():
        window_idx = df_results.index.get_loc(idx)
        start_idx = window_idx * window_size
        end_idx = start_idx + window_size
        
        if end_idx > len(df_raw):
            continue
        
        # Obtener datos crudos de esta ventana
        window_data = df_raw.iloc[start_idx:end_idx]
        
        var_norm = row['var_total'] / baseline_var
        ratio_vh = row['ratio_vert_horiz']
        
        # Ver ventanas adyacentes
        prev_behavior = df_results.iloc[window_idx - 1]['behavior'] if window_idx > 0 else 'START'
        next_behavior = df_results.iloc[window_idx + 1]['behavior'] if window_idx < len(df_results) - 1 else 'END'
        
        # Clasificar
        es_transicion = prev_behavior != next_behavior and prev_behavior != 'OTHER' and next_behavior != 'OTHER'
        
        # Analizar patrón
        std_x = window_data['accel_x'].std()
        std_y = window_data['accel_y'].std()
        std_z = window_data['accel_z'].std()
        
        coef_variacion = np.std([std_x, std_y, std_z]) / np.mean([std_x, std_y, std_z])
        
        info = {
            'window': window_idx,
            'timestamp': row['timestamp'],
            'var_norm': var_norm,
            'ratio_vh': ratio_vh,
            'prev': prev_behavior,
            'next': next_behavior,
            'coef_var': coef_variacion,
            'var_total': row['var_total']
        }
        
        if es_transicion:
            categorias['transiciones'].append(info)
        elif var_norm < 1.5:
            categorias['muy_quieto'].append(info)
        elif var_norm < 5.0:
            categorias['intermedio_bajo'].append(info)
        elif var_norm < 25.0:
            categorias['intermedio_alto'].append(info)
        elif coef_variacion > 0.3:
            categorias['erratico'].append(info)
        else:
            categorias['intermedio_alto'].append(info)
    
    # Resumen por categoría
    print("\n🔍 CATEGORIZACIÓN DE VENTANAS OTHER:\n")
    
    total = len(df_other)
    
    # 1. Transiciones
    n = len(categorias['transiciones'])
    if n > 0:
        print(f"1️⃣  TRANSICIONES entre comportamientos: {n} ventanas ({n/total*100:.1f}%)")
        print(f"   Ejemplos:")
        for v in categorias['transiciones'][:3]:
            print(f"     • Ventana {v['window']}: {v['prev']} → OTHER → {v['next']} (var={v['var_norm']:.1f}×, ratio={v['ratio_vh']:.2f})")
        print(f"   💡 Giroscopio: NO ayuda (son cambios de estado normales)")
    
    # 2. Muy quieto
    n = len(categorias['muy_quieto'])
    if n > 0:
        print(f"\n2️⃣  MUY QUIETO (< 1.5× baseline): {n} ventanas ({n/total*100:.1f}%)")
        print(f"   Varianza promedio: {np.mean([v['var_total'] for v in categorias['muy_quieto']]):.0f}")
        for v in categorias['muy_quieto'][:3]:
            print(f"     • Ventana {v['window']}: var={v['var_norm']:.2f}×, ratio={v['ratio_vh']:.2f}")
        print(f"   💡 Giroscopio: PUEDE ayudar si el animal está echado sin moverse")
    
    # 3. Intermedio bajo
    n = len(categorias['intermedio_bajo'])
    if n > 0:
        print(f"\n3️⃣  ACTIVIDAD INTERMEDIA BAJA (1.5-5× baseline): {n} ventanas ({n/total*100:.1f}%)")
        print(f"   Entre RESTING y GRAZING")
        for v in categorias['intermedio_bajo'][:3]:
            print(f"     • Ventana {v['window']}: var={v['var_norm']:.1f}×, ratio={v['ratio_vh']:.2f}")
        print(f"   💡 Giroscopio: PUEDE ayudar a distinguir rumia de movimientos pequeños")
    
    # 4. Intermedio alto
    n = len(categorias['intermedio_alto'])
    if n > 0:
        print(f"\n4️⃣  ACTIVIDAD INTERMEDIA ALTA (5-25× baseline): {n} ventanas ({n/total*100:.1f}%)")
        print(f"   Entre GRAZING y WALKING")
        for v in categorias['intermedio_alto'][:3]:
            print(f"     • Ventana {v['window']}: var={v['var_norm']:.1f}×, ratio={v['ratio_vh']:.2f}")
        print(f"   💡 Giroscopio: PUEDE ayudar a distinguir pastoreo de caminata lenta")
    
    # 5. Errático
    n = len(categorias['erratico'])
    if n > 0:
        print(f"\n5️⃣  MOVIMIENTOS ERRÁTICOS (coef. variación alto): {n} ventanas ({n/total*100:.1f}%)")
        print(f"   Posibles comportamientos: rascándose, sacudiéndose, etc.")
        for v in categorias['erratico'][:3]:
            print(f"     • Ventana {v['window']}: var={v['var_norm']:.1f}×, coef_var={v['coef_var']:.2f}")
        print(f"   💡 Giroscopio: SÍ ayuda mucho (detecta rotaciones)")
    
    # VEREDICTO
    print("\n" + "="*70)
    print("🎯 VEREDICTO: ¿VALE LA PENA EL GIROSCOPIO?")
    print("="*70)
    
    n_transiciones = len(categorias['transiciones'])
    n_erratico = len(categorias['erratico'])
    n_intermedio = len(categorias['intermedio_bajo']) + len(categorias['intermedio_alto'])
    n_muy_quieto = len(categorias['muy_quieto'])
    
    print(f"\nDesglose del {total} ventanas OTHER:")
    print(f"  • Transiciones: {n_transiciones} ({n_transiciones/total*100:.0f}%) - Giroscopio NO ayuda")
    print(f"  • Intermedias: {n_intermedio} ({n_intermedio/total*100:.0f}%) - Giroscopio PUEDE ayudar")
    print(f"  • Muy quieto: {n_muy_quieto} ({n_muy_quieto/total*100:.0f}%) - Giroscopio PUEDE ayudar")
    print(f"  • Erráticas: {n_erratico} ({n_erratico/total*100:.0f}%) - Giroscopio SÍ ayuda")
    
    ventanas_mejorables = n_intermedio + n_muy_quieto + n_erratico
    mejora_potencial = (ventanas_mejorables / len(df_results)) * 100
    
    print(f"\n📊 Resumen:")
    print(f"  • Ventanas donde giroscopio PODRÍA ayudar: {ventanas_mejorables}/{total}")
    print(f"  • Mejora potencial: de {total/len(df_results)*100:.1f}% OTHER → ~{(total-ventanas_mejorables)/len(df_results)*100:.1f}% OTHER")
    print(f"  • Mejora absoluta: reducir ~{mejora_potencial:.1f}% de datos sin clasificar")
    
    if mejora_potencial < 5:
        print(f"\n⚠️  CONCLUSIÓN: Giroscopio tendría poco impacto (< 5%)")
        print(f"   → NO vale la pena la complejidad adicional")
    elif mejora_potencial < 10:
        print(f"\n💭 CONCLUSIÓN: Giroscopio podría ayudar moderadamente (~{mejora_potencial:.0f}%)")
        print(f"   → Depende de si necesitás esa precisión extra")
    else:
        print(f"\n✅ CONCLUSIÓN: Giroscopio SÍ vale la pena (~{mejora_potencial:.0f}% mejora)")
        print(f"   → Recomiendo implementarlo")
    
    print("\n" + "="*70)
    
    return categorias


if __name__ == '__main__':
    analizar_other_detallado(
        'results/dia23_11_57_v3/dia23_11_57_fixed_results.csv',
        'data/raw/dia23_11_57_fixed.csv',
        'results/dia23_11_57_v3/dia23_11_57_fixed_calibration.json'
    )
