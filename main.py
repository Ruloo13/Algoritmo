"""
Script Principal - Clasificador de Comportamiento Animal
=========================================================

Script ejecutable para procesar datos de acelerómetro y clasificar
comportamientos de animales (descanso, rumia, pastoreo, caminata).

Uso:
----
    python main.py <archivo_csv> [opciones]

Ejemplos:
---------
    # Procesamiento básico con calibración dinámica
    python main.py data/raw/animal_001.csv

    # Sin calibración dinámica (usa umbrales absolutos)
    python main.py data/raw/animal_001.csv --no-dynamic

    # Especificar directorio de salida
    python main.py data/raw/animal_001.csv --output results/experimento1

    # Procesar múltiples archivos
    python main.py data/raw/*.csv

Autor: Sistema de Clasificación de Comportamiento Animal
Fecha: Diciembre 2025
"""

import argparse
import sys
from pathlib import Path

# Agregar el directorio src al path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.pipeline import complete_pipeline, process_multiple_files
from src import config


def parse_arguments():
    """Parsea argumentos de línea de comandos."""
    
    parser = argparse.ArgumentParser(
        description='Clasificador de comportamiento animal basado en acelerómetro',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Comportamientos detectados:
  - RESTING: Descanso/hechada
  - RUMINATING: Rumia
  - GRAZING: Pastoreo/comiendo
  - WALKING: Caminata
  - OTHER: Otros comportamientos

Formato del CSV de entrada:
  Debe contener las columnas configuradas en src/config.py:
  - timestamp: Marca temporal
  - accel_x, accel_y, accel_z: Aceleraciones en 3 ejes

Para más información, consulta README.md
        """
    )
    
    parser.add_argument(
        'input',
        nargs='+',
        help='Archivo(s) CSV con datos de acelerómetro'
    )
    
    parser.add_argument(
        '--no-dynamic',
        action='store_true',
        help='No usar calibración dinámica (usa umbrales absolutos)'
    )
    
    parser.add_argument(
        '--output', '-o',
        default=config.RESULTS_DIR,
        help=f'Directorio de salida (default: {config.RESULTS_DIR})'
    )
    
    parser.add_argument(
        '--no-save',
        action='store_true',
        help='No guardar resultados (solo mostrar resumen)'
    )
    
    parser.add_argument(
        '--sample-rate',
        type=int,
        default=config.SAMPLE_RATE,
        help=f'Frecuencia de muestreo en Hz (default: {config.SAMPLE_RATE})'
    )
    
    parser.add_argument(
        '--window-size',
        type=int,
        default=config.WINDOW_SIZE,
        help=f'Tamaño de ventana en muestras (default: {config.WINDOW_SIZE})'
    )
    
    parser.add_argument(
        '--use-gyro',
        action='store_true',
        help='Usar datos de giroscopio para refinar clasificación (requiere columnas gyro_x, gyro_y, gyro_z)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Modo verbose (más información de debug)'
    )
    
    return parser.parse_args()


def validate_input_files(file_list):
    """Valida que los archivos de entrada existan."""
    
    valid_files = []
    
    for filepath in file_list:
        path = Path(filepath)
        
        if not path.exists():
            print(f"⚠️  Archivo no encontrado: {filepath}")
            continue
        
        if not path.is_file():
            print(f"⚠️  No es un archivo: {filepath}")
            continue
        
        if path.suffix.lower() not in ['.csv', '.txt']:
            print(f"⚠️  Formato no soportado: {filepath} (esperado .csv)")
            continue
        
        valid_files.append(str(path))
    
    return valid_files


def print_banner():
    """Imprime el banner del programa."""
    
    banner = """
╔══════════════════════════════════════════════════════════════════════╗
║                                                                      ║
║     CLASIFICADOR DE COMPORTAMIENTO ANIMAL                           ║
║     Basado en datos de acelerómetro                                 ║
║                                                                      ║
║     Comportamientos: RESTING | RUMINATING | GRAZING | WALKING       ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def main():
    """Función principal del script."""
    
    # Parsear argumentos
    args = parse_arguments()
    
    # Actualizar config si se especificaron parámetros
    if args.sample_rate != config.SAMPLE_RATE:
        config.SAMPLE_RATE = args.sample_rate
        print(f"ℹ️  Frecuencia de muestreo cambiada a: {args.sample_rate} Hz")
    
    if args.window_size != config.WINDOW_SIZE:
        config.WINDOW_SIZE = args.window_size
        print(f"ℹ️  Tamaño de ventana cambiado a: {args.window_size} muestras")
    
    # Validar archivos de entrada
    valid_files = validate_input_files(args.input)
    
    if not valid_files:
        print("\n❌ Error: No hay archivos válidos para procesar")
        sys.exit(1)
    
    print(f"\n✓ Archivos válidos encontrados: {len(valid_files)}")
    
    # Imprimir banner
    print_banner()
    
    # Configuración
    use_dynamic = not args.no_dynamic
    save_results = not args.no_save
    output_dir = args.output
    use_gyro = args.use_gyro
    
    print("CONFIGURACIÓN:")
    print(f"  Calibración dinámica: {'SÍ' if use_dynamic else 'NO'}")
    print(f"  Guardar resultados: {'SÍ' if save_results else 'NO'}")
    print(f"  Directorio de salida: {output_dir}")
    print(f"  Frecuencia de muestreo: {config.SAMPLE_RATE} Hz")
    print(f"  Tamaño de ventana: {config.WINDOW_SIZE} muestras ({config.WINDOW_SIZE/config.SAMPLE_RATE:.1f} seg)")
    if use_gyro:
        print(f"  Usar giroscopio: SÍ")
    print()
    
    # Procesar archivos
    try:
        if len(valid_files) == 1:
            # Procesar un solo archivo
            filepath = valid_files[0]
            
            results_df, gravity_ref, intensity_params = complete_pipeline(
                filepath=filepath,
                use_dynamic_calibration=use_dynamic,
                save_results=save_results,
                output_dir=output_dir,
                use_gyro=use_gyro
            )
            
            print("\n✓ Procesamiento completado exitosamente")
            
            if args.verbose:
                print("\nPrimeras 10 clasificaciones:")
                print(results_df[['timestamp', 'behavior', 'var_total', 'ratio_vert_horiz']].head(10))
        
        else:
            # Procesar múltiples archivos
            print(f"\nProcesando {len(valid_files)} archivos...")
            
            results_dict = process_multiple_files(
                file_list=valid_files,
                use_dynamic_calibration=use_dynamic,
                output_dir=output_dir
            )
            
            print(f"\n✓ Batch completado: {len(results_dict)}/{len(valid_files)} archivos procesados")
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Procesamiento interrumpido por el usuario")
        sys.exit(1)
    
    except Exception as e:
        print(f"\n\n❌ Error durante el procesamiento:")
        print(f"   {type(e).__name__}: {e}")
        
        if args.verbose:
            import traceback
            print("\nTraceback completo:")
            traceback.print_exc()
        
        sys.exit(1)
    
    print("\n" + "="*70)
    print("✓ EJECUCIÓN COMPLETADA")
    print("="*70)
    
    if save_results:
        print(f"\nResultados guardados en: {output_dir}/")
        print("Archivos generados:")
        print("  - *_results.csv: Clasificaciones y features por ventana")
        print("  - *_calibration.json: Parámetros de calibración")
        print("  - *_summary.txt: Resumen estadístico")


if __name__ == '__main__':
    main()
