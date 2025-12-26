"""
Ejemplo de uso de orientación avanzada con giroscopio
======================================================

Muestra cómo usar el módulo orientation.py si tus datos incluyen giroscopio.
"""

import numpy as np
import pandas as pd

# Supongamos que tu CSV tiene giroscopio
# timestamp,accel_x,accel_y,accel_z,gyro_x,gyro_y,gyro_z

def ejemplo_con_giroscopio():
    """
    Ejemplo completo de procesamiento con giroscopio.
    """
    
    # 1. CARGAR DATOS (simulado)
    print("="*70)
    print("EJEMPLO: Procesamiento con Giroscopio")
    print("="*70)
    
    # Simulamos datos (en la realidad, cargarías tu CSV)
    n_samples = 9000
    
    # Acelerómetro: animal quieto al inicio
    accel_data = np.random.randn(n_samples, 3) * 0.02
    accel_data[:, 2] += 9.8  # Gravedad en Z
    
    # Giroscopio: casi quieto al inicio, luego movimientos
    gyro_data = np.random.randn(n_samples, 3) * 0.01
    
    # Agregar movimiento después de los primeros 500 puntos
    # Simular giro de cabeza en muestras 1000-1500
    gyro_data[1000:1500, 2] += np.sin(np.linspace(0, 4*np.pi, 500)) * 1.5  # Yaw
    
    # Simular nodding (arriba-abajo) en muestras 2000-2500
    gyro_data[2000:2500, 1] += np.sin(np.linspace(0, 6*np.pi, 500)) * 2.0  # Pitch
    
    print(f"Datos simulados: {n_samples} muestras")
    print(f"  Acelerómetro: shape {accel_data.shape}")
    print(f"  Giroscopio: shape {gyro_data.shape}")
    
    # 2. CALIBRACIÓN CON GIROSCOPIO
    from src.orientation import calibrate_orientation_with_gyro
    
    calibration = calibrate_orientation_with_gyro(
        accel_data[:500],  # Primeros 10 segundos
        gyro_data[:500],
        sample_rate=50.0
    )
    
    # 3. PROCESAR VENTANAS
    from src.orientation import compute_orientation_features
    from src.processing import decompose_accelerations, compute_window_features
    
    window_size = 256
    results = []
    
    print("\nProcesando ventanas con orientación...")
    
    for i in range(0, len(accel_data) - window_size, window_size):
        accel_window = accel_data[i:i+window_size]
        gyro_window = gyro_data[i:i+window_size]
        
        # Features de acelerómetro (como antes)
        components = decompose_accelerations(
            accel_window, 
            calibration['gravity_ref'], 
            calibration['g_magnitude']
        )
        accel_features = compute_window_features(components, None)
        
        # Features de orientación (NUEVO)
        orient_features = compute_orientation_features(
            accel_window,
            gyro_window,
            calibration,
            sample_rate=50.0
        )
        
        # Clasificar con orientación
        from src.orientation import classify_with_orientation
        behavior = classify_with_orientation(accel_features, orient_features)
        
        results.append({
            'window': i // window_size,
            'behavior': behavior,
            'mean_roll_deg': np.degrees(orient_features['mean_roll']),
            'mean_pitch_deg': np.degrees(orient_features['mean_pitch']),
            'max_yaw_rate': orient_features['max_gyro_z'],
            'is_turning': orient_features['is_turning'],
            'is_nodding': orient_features['is_nodding']
        })
    
    # 4. MOSTRAR RESULTADOS
    results_df = pd.DataFrame(results)
    
    print(f"\n✓ Procesadas {len(results)} ventanas")
    print("\nComportamientos detectados:")
    print(results_df['behavior'].value_counts())
    
    print("\nVentanas con giros de cabeza detectados:")
    turns = results_df[results_df['is_turning']]
    if len(turns) > 0:
        print(f"  {len(turns)} ventanas (ventanas {turns['window'].min()}-{turns['window'].max()})")
        print(f"  Velocidad angular máxima: {turns['max_yaw_rate'].max():.2f} rad/s")
    
    print("\nVentanas con nodding (arriba-abajo) detectados:")
    nods = results_df[results_df['is_nodding']]
    if len(nods) > 0:
        print(f"  {len(nods)} ventanas (ventanas {nods['window'].min()}-{nods['window'].max()})")
    
    return results_df


def comparacion_con_sin_gyro():
    """
    Muestra diferencia entre clasificación con y sin giroscopio.
    """
    print("\n" + "="*70)
    print("COMPARACIÓN: Con Giroscopio vs Sin Giroscopio")
    print("="*70)
    
    print("\n📊 SIN GIROSCOPIO (actual):")
    print("  Detecta:")
    print("    ✓ RESTING - animal quieto")
    print("    ✓ RUMINATING - movimientos pequeños verticales")
    print("    ✓ GRAZING - movimientos verticales dominantes")
    print("    ✓ WALKING - movimientos horizontales dominantes")
    print("    ✓ OTHER - no clasificable")
    print("  Total: 5 comportamientos")
    
    print("\n📊 CON GIROSCOPIO (extendido):")
    print("  Detecta todo lo anterior MÁS:")
    print("    ✓ LYING_LEFT - hechado lado izquierdo (roll < -45°)")
    print("    ✓ LYING_RIGHT - hechado lado derecho (roll > 45°)")
    print("    ✓ HEAD_TURN - giro de cabeza (yaw alto)")
    print("    ✓ HEAD_UP - cabeza arriba/alerta (pitch positivo)")
    print("    ✓ HEAD_DOWN - cabeza abajo/olfateando (pitch negativo)")
    print("    ✓ SCRATCHING - rascándose (multi-eje errático)")
    print("  Total: 11 comportamientos")
    
    print("\n💡 VENTAJAS DEL GIROSCOPIO:")
    print("  • Distingue orientación específica (izq/der, arriba/abajo)")
    print("  • Detecta rotaciones puras (sin traslación)")
    print("  • Detecta comportamientos complejos (scratching)")
    print("  • Mayor precisión en transiciones")
    
    print("\n⚠️  DESVENTAJAS:")
    print("  • Requiere datos de giroscopio (no siempre disponible)")
    print("  • Más complejo de calibrar")
    print("  • Más sensible a ruido")
    print("  • Deriva del giroscopio en largos períodos")
    
    print("\n🎯 RECOMENDACIÓN:")
    print("  • Si SOLO necesitas los 4 comportamientos básicos:")
    print("    → Usa algoritmo actual (sin giroscopio) ✓")
    print("  • Si necesitas orientación específica o más comportamientos:")
    print("    → Agrega giroscopio con orientation.py ✓")


if __name__ == '__main__':
    # Descomentar si tienes datos reales con giroscopio
    # results = ejemplo_con_giroscopio()
    
    # Mostrar comparación
    comparacion_con_sin_gyro()
    
    print("\n" + "="*70)
    print("Para usar con tus datos reales:")
    print("="*70)
    print("1. Asegúrate que tu CSV tenga: gyro_x, gyro_y, gyro_z")
    print("2. Modifica config.py para agregar nombres de columnas gyro")
    print("3. Importa 'orientation' en pipeline.py")
    print("4. Llama a calibrate_orientation_with_gyro() en lugar de calibrate_orientation()")
    print("5. Usa compute_orientation_features() junto con compute_window_features()")
