"""
Script para procesar TUS datos reales
======================================

Úsalo para probar el algoritmo con tus archivos CSV de animales.
"""

import sys
from pathlib import Path

def procesar_mis_datos():
    """
    Guía interactiva para procesar tus datos.
    """
    print("="*70)
    print("PROCESAMIENTO DE TUS DATOS REALES")
    print("="*70)
    
    print("\n1️⃣  PASO 1: Ubicar tu archivo CSV")
    print("-" * 70)
    print("Por favor ingresa la ruta completa a tu archivo CSV.")
    print("Ejemplo: C:\\Users\\lucia\\datos\\animal_001.csv")
    print()
    
    csv_path = input("Ruta del archivo CSV: ").strip().strip('"')
    
    # Validar que existe
    if not Path(csv_path).exists():
        print(f"❌ ERROR: No se encuentra el archivo: {csv_path}")
        print("\nVerifica la ruta e intenta nuevamente.")
        return
    
    print(f"✓ Archivo encontrado: {csv_path}")
    
    # 2. INSPECCIONAR COLUMNAS
    print("\n2️⃣  PASO 2: Inspeccionar formato del CSV")
    print("-" * 70)
    
    import pandas as pd
    try:
        # Leer solo las primeras filas para ver estructura
        df_sample = pd.read_csv(csv_path, nrows=5)
        print(f"✓ CSV cargado correctamente")
        print(f"  Columnas encontradas: {list(df_sample.columns)}")
        print(f"\nPrimeras filas:")
        print(df_sample)
        
        # Verificar columnas de acelerómetro
        print("\n3️⃣  PASO 3: Verificar columnas de acelerómetro")
        print("-" * 70)
        
        required_cols = ['accel_x', 'accel_y', 'accel_z']
        missing = [col for col in required_cols if col not in df_sample.columns]
        
        if missing:
            print(f"⚠️  No se encontraron las columnas esperadas: {missing}")
            print(f"\nTus columnas son: {list(df_sample.columns)}")
            print("\nOpciones:")
            print("  A) Renombrar columnas en tu CSV")
            print("  B) Modificar config.py con tus nombres de columnas")
            
            print("\n¿Cuáles son tus columnas de aceleración? (X, Y, Z)")
            col_x = input("  Columna X: ").strip()
            col_y = input("  Columna Y: ").strip()
            col_z = input("  Columna Z: ").strip()
            
            # Actualizar config.py
            print("\n📝 Actualizando config.py...")
            from src import config
            config.CSV_COLUMNS['accel_x'] = col_x
            config.CSV_COLUMNS['accel_y'] = col_y
            config.CSV_COLUMNS['accel_z'] = col_z
            print("✓ Configuración actualizada")
        else:
            print("✓ Columnas correctas: accel_x, accel_y, accel_z encontradas")
        
        # 4. PROCESAR
        print("\n4️⃣  PASO 4: Procesar archivo")
        print("-" * 70)
        
        use_calibration = input("\n¿Usar calibración automática? (S/N) [S]: ").strip().upper()
        use_calibration = use_calibration != 'N'
        
        output_dir = Path('results') / Path(csv_path).stem
        
        print(f"\n🚀 Procesando archivo...")
        print(f"  Entrada: {csv_path}")
        print(f"  Salida: {output_dir}")
        print(f"  Calibración: {'Activada (RECOMENDADO)' if use_calibration else 'Desactivada'}")
        
        # Ejecutar pipeline
        from src.pipeline import complete_pipeline
        
        results = complete_pipeline(
            csv_path,
            output_dir=str(output_dir),
            no_dynamic_calibration=not use_calibration,
            sample_rate=50.0,  # Ajusta si tu frecuencia es diferente
            window_size=256
        )
        
        print("\n" + "="*70)
        print("✅ PROCESAMIENTO COMPLETADO")
        print("="*70)
        print(f"\n📊 Estadísticas:")
        print(f"  Total de ventanas procesadas: {len(results)}")
        
        # Contar comportamientos
        from collections import Counter
        behavior_counts = Counter([r['behavior'] for r in results])
        print(f"\n🐄 Comportamientos detectados:")
        for behavior, count in behavior_counts.most_common():
            percentage = (count / len(results)) * 100
            print(f"  {behavior:15s}: {count:4d} ventanas ({percentage:5.1f}%)")
        
        print(f"\n📁 Archivos generados en: {output_dir}/")
        print(f"  • results.csv - resultados detallados")
        print(f"  • results.json - formato JSON")
        print(f"  • summary.txt - resumen legible")
        
        if use_calibration and results:
            calib_file = output_dir / 'calibration_params.json'
            if calib_file.exists():
                print(f"  • calibration_params.json - parámetros de calibración")
        
        print("\n💡 Próximos pasos:")
        print("  1. Revisar results.csv para ver las clasificaciones")
        print("  2. Si tenés video, comparar con validation.py")
        print("  3. Ajustar umbrales en config.py si es necesario")
        
        return results
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return None


def procesar_multiple():
    """
    Procesar múltiples archivos a la vez.
    """
    print("="*70)
    print("PROCESAMIENTO POR LOTES")
    print("="*70)
    
    print("\nIngresa el directorio que contiene tus archivos CSV:")
    data_dir = input("Directorio: ").strip().strip('"')
    
    if not Path(data_dir).exists():
        print(f"❌ ERROR: Directorio no encontrado: {data_dir}")
        return
    
    # Buscar archivos CSV
    csv_files = list(Path(data_dir).glob('*.csv'))
    
    if not csv_files:
        print(f"❌ No se encontraron archivos CSV en: {data_dir}")
        return
    
    print(f"\n✓ Encontrados {len(csv_files)} archivos CSV:")
    for i, f in enumerate(csv_files, 1):
        print(f"  {i}. {f.name}")
    
    confirm = input(f"\n¿Procesar todos estos archivos? (S/N) [S]: ").strip().upper()
    if confirm == 'N':
        return
    
    print("\n🚀 Procesando archivos...")
    
    from src.pipeline import process_multiple_files
    
    results = process_multiple_files(
        [str(f) for f in csv_files],
        output_base_dir='results',
        no_dynamic_calibration=False,
        sample_rate=50.0,
        window_size=256
    )
    
    print(f"\n✅ Procesados {len(results)} archivos")
    print(f"📁 Resultados en: results/")


if __name__ == '__main__':
    print("\n¿Qué querés hacer?\n")
    print("1) Procesar UN archivo")
    print("2) Procesar MÚLTIPLES archivos")
    print("3) Salir")
    
    opcion = input("\nOpción (1/2/3): ").strip()
    
    if opcion == '1':
        procesar_mis_datos()
    elif opcion == '2':
        procesar_multiple()
    else:
        print("Saliendo...")
