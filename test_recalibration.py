"""
Script de prueba para sistema de recalibración adaptativa
"""

import numpy as np
import pandas as pd
from src.recalibration import (
    adaptive_recalibration,
    detect_orientation_drift,
    find_recalibration_windows,
    get_calibration_for_timestamp
)

def test_recalibration_system():
    """
    Prueba el sistema de recalibración con dataset real
    """
    print("="*70)
    print("PRUEBA DEL SISTEMA DE RECALIBRACIÓN ADAPTATIVA")
    print("="*70)
    
    # Cargar datos de 24 horas
    filepath = "data/raw/data_gyro/data_105_128_gyro_consolidated.csv"
    
    try:
        print(f"\nCargando datos de: {filepath}")
        data = pd.read_csv(filepath)
        print(f"✓ Datos cargados: {len(data)} muestras")
        
        # Extraer datos necesarios
        accel_data = data[['accel_x', 'accel_y', 'accel_z']].values
        timestamps = data['timestamp'].values
        
        duration_hours = (timestamps[-1] - timestamps[0]) / 3600.0
        print(f"✓ Duración: {duration_hours:.1f} horas")
        
        # Ejecutar recalibración adaptativa
        print("\n" + "-"*70)
        calibrations = adaptive_recalibration(
            accel_data,
            timestamps,
            recalibration_interval_hours=6.0,
            drift_threshold_degrees=15.0
        )
        
        # Mostrar resultados
        print("\n" + "="*70)
        print("RESUMEN DE CALIBRACIONES")
        print("="*70)
        
        sorted_times = sorted(calibrations.keys())
        
        for i, cal_time in enumerate(sorted_times, 1):
            cal = calibrations[cal_time]
            hours = (cal_time - timestamps[0]) / 3600.0
            
            print(f"\n[{i}] Calibración en T={hours:.2f}h:")
            print(f"    Razón: {cal['reason']}")
            print(f"    Desviación: {cal['drift_angle']:.2f}°")
            print(f"    Vector gravedad: [{cal['gravity_ref'][0]:+.4f}, "
                  f"{cal['gravity_ref'][1]:+.4f}, {cal['gravity_ref'][2]:+.4f}]")
            print(f"    Magnitud: {cal['g_magnitude']:.2f} miliG")
        
        # Análisis de desviación
        print("\n" + "="*70)
        print("ANÁLISIS DE DESVIACIÓN DEL COLLAR")
        print("="*70)
        
        if len(calibrations) > 1:
            drifts = []
            for i in range(1, len(sorted_times)):
                prev_time = sorted_times[i-1]
                curr_time = sorted_times[i]
                
                prev_gravity = calibrations[prev_time]['gravity_ref']
                curr_gravity = calibrations[curr_time]['gravity_ref']
                
                _, drift = detect_orientation_drift(curr_gravity, prev_gravity)
                drifts.append(drift)
                
                time_diff = (curr_time - prev_time) / 3600.0
                print(f"Período {i}: {time_diff:.1f}h → Desviación: {drift:.2f}°")
            
            if drifts:
                print(f"\nDesviación promedio: {np.mean(drifts):.2f}°")
                print(f"Desviación máxima: {np.max(drifts):.2f}°")
                print(f"Desviación mínima: {np.min(drifts):.2f}°")
        else:
            print("Solo se realizó la calibración inicial (collar no se movió)")
        
        # Ejemplo de uso en procesamiento
        print("\n" + "="*70)
        print("EJEMPLO DE USO EN PROCESAMIENTO")
        print("="*70)
        
        # Simular procesamiento en diferentes momentos
        test_times = [
            timestamps[0],                          # Inicio
            timestamps[0] + 3600 * 3,              # 3 horas
            timestamps[0] + 3600 * 7,              # 7 horas
            timestamps[0] + 3600 * 12,             # 12 horas
            timestamps[0] + 3600 * 18,             # 18 horas
            timestamps[-1]                          # Final
        ]
        
        print("\nCalibración usada en diferentes momentos del día:")
        for test_time in test_times:
            if test_time > timestamps[-1]:
                test_time = timestamps[-1]
            
            cal = get_calibration_for_timestamp(test_time, calibrations)
            hours = (test_time - timestamps[0]) / 3600.0
            
            # Encontrar timestamp de la calibración
            cal_timestamp = None
            for ts, c in calibrations.items():
                if np.array_equal(c['gravity_ref'], cal['gravity_ref']):
                    cal_timestamp = ts
                    break
            
            if cal_timestamp is not None:
                cal_hours = (cal_timestamp - timestamps[0]) / 3600.0
                print(f"  T={hours:5.1f}h → Usando calibración de T={cal_hours:.1f}h")
        
        print("\n" + "="*70)
        print("✓ PRUEBA COMPLETADA")
        print("="*70)
        
        return calibrations
        
    except FileNotFoundError:
        print(f"⚠️  Archivo no encontrado: {filepath}")
        print("   Por favor ejecuta este script desde el directorio raíz del proyecto")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    calibrations = test_recalibration_system()
    
    if calibrations:
        print(f"\n✓ Sistema de recalibración funcional")
        print(f"✓ Total de calibraciones: {len(calibrations)}")
