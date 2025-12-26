"""
Paquete de Clasificación de Comportamiento Animal
=================================================

Este paquete implementa un algoritmo completo para clasificar comportamientos
de animales basado en datos de acelerómetro y giroscopio.

Módulos:
--------
- config: Configuración y parámetros del algoritmo
- utils: Utilidades para procesamiento de ventanas
- calibration: Calibración de orientación e intensidad
- processing: Descomposición de señales y extracción de features
- classifier: Clasificación de comportamientos
- pipeline: Pipeline completo de procesamiento
- validation: Validación y ajuste de umbrales

Uso básico:
-----------
>>> from src.pipeline import complete_pipeline
>>> results_df, gravity, intensity = complete_pipeline('data.csv')
>>> print(results_df['behavior'].value_counts())

Para más información, consulta README.md
"""

__version__ = '1.0.0'
__author__ = 'Sistema de Clasificación de Comportamiento Animal'

from . import config
from .pipeline import complete_pipeline, process_multiple_files
from .calibration import calibrate_orientation, calibrate_intensity
from .processing import decompose_accelerations, compute_window_features
from .classifier import classify_absolute, classify_relative
from .validation import interactive_threshold_tuning

__all__ = [
    'config',
    'complete_pipeline',
    'process_multiple_files',
    'calibrate_orientation',
    'calibrate_intensity',
    'decompose_accelerations',
    'compute_window_features',
    'classify_absolute',
    'classify_relative',
    'interactive_threshold_tuning'
]
