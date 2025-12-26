"""
Utilidades para procesamiento de datos de acelerómetro
======================================================

Funciones auxiliares para manejo de ventanas y búsqueda de períodos quietos.
"""

import numpy as np
from typing import List, Tuple
from . import config


def create_windows(data: np.ndarray, window_size: int = None, overlap: int = None) -> List[np.ndarray]:
    """
    Divide un array de datos en ventanas de tamaño fijo.
    
    Parámetros:
    -----------
    data : np.ndarray
        Array de datos de shape (N, 3) o (N,)
    window_size : int, opcional
        Tamaño de cada ventana en muestras. Por defecto usa config.WINDOW_SIZE
    overlap : int, opcional
        Número de muestras de solapamiento. Por defecto usa config.WINDOW_OVERLAP
    
    Retorna:
    --------
    List[np.ndarray]
        Lista de ventanas, cada una de shape (window_size, 3) o (window_size,)
    
    Ejemplo:
    --------
    >>> data = np.random.rand(1000, 3)
    >>> windows = create_windows(data, window_size=256, overlap=0)
    >>> len(windows)
    3  # 1000 / 256 = 3.9, se descartan las últimas muestras
    """
    if window_size is None:
        window_size = config.WINDOW_SIZE
    if overlap is None:
        overlap = config.WINDOW_OVERLAP
    
    stride = window_size - overlap
    n_samples = len(data)
    windows = []
    
    for start in range(0, n_samples - window_size + 1, stride):
        end = start + window_size
        windows.append(data[start:end])
    
    return windows


def find_stillest_window(data: np.ndarray, window_size: int = 500, search_duration: int = 120) -> np.ndarray:
    """
    Encuentra la ventana más quieta (menor varianza) en un conjunto de datos.
    Útil cuando la calibración inicial no es válida porque el animal se movió.
    
    Parámetros:
    -----------
    data : np.ndarray
        Array de datos de aceleraciones de shape (N, 3)
    window_size : int, opcional
        Tamaño de la ventana a buscar (default: 500 muestras = 10 seg a 50Hz)
    search_duration : int, opcional
        Duración en segundos a buscar (default: 120 seg = 2 minutos)
    
    Retorna:
    --------
    np.ndarray
        Ventana más quieta de shape (window_size, 3)
    
    Ejemplo:
    --------
    >>> data = np.random.rand(6000, 3)  # 2 minutos a 50Hz
    >>> quiet_window = find_stillest_window(data, window_size=500)
    >>> quiet_window.shape
    (500, 3)
    """
    # Calcular cuántas muestras buscar
    search_samples = min(search_duration * config.SAMPLE_RATE, len(data))
    
    # Dividir en ventanas candidatas
    min_variance = float('inf')
    best_window = None
    
    stride = window_size // 2  # Buscar cada medio window para mejor cobertura
    
    for start in range(0, search_samples - window_size + 1, stride):
        end = start + window_size
        candidate = data[start:end]
        
        # Calcular varianza total (suma de varianzas en cada eje)
        variances = np.var(candidate, axis=0)
        total_variance = np.sum(variances)
        
        if total_variance < min_variance:
            min_variance = total_variance
            best_window = candidate
    
    if best_window is None:
        # Fallback: retornar las primeras window_size muestras
        print(f"ADVERTENCIA: No se encontró ventana quieta. Usando primeros {window_size} puntos.")
        best_window = data[:window_size]
    else:
        print(f"Ventana más quieta encontrada con varianza total: {min_variance:.6f}")
    
    return best_window


def calculate_window_variance(window: np.ndarray) -> float:
    """
    Calcula la varianza total de una ventana (suma de varianzas por eje).
    
    Parámetros:
    -----------
    window : np.ndarray
        Ventana de datos de shape (N, 3)
    
    Retorna:
    --------
    float
        Varianza total
    """
    variances = np.var(window, axis=0)
    return np.sum(variances)


def smooth_classifications(classifications: np.ndarray, filter_size: int = None) -> np.ndarray:
    """
    Aplica un filtro de mediana para suavizar clasificaciones temporales.
    Útil para eliminar clasificaciones espurias de corta duración.
    
    Parámetros:
    -----------
    classifications : np.ndarray
        Array de clasificaciones (strings o códigos numéricos)
    filter_size : int, opcional
        Tamaño del filtro de mediana. Por defecto usa config.MEDIAN_FILTER_SIZE
    
    Retorna:
    --------
    np.ndarray
        Clasificaciones suavizadas
    
    Nota:
    -----
    Para aplicar filtro de mediana a strings, primero se mapean a códigos numéricos,
    se aplica el filtro, y luego se mapean de vuelta.
    """
    if filter_size is None:
        filter_size = config.MEDIAN_FILTER_SIZE
    
    if filter_size < 2:
        return classifications
    
    # Si son strings, mapear a códigos
    if classifications.dtype == object or classifications.dtype.kind == 'U':
        # Crear mapeo bidireccional
        unique_classes = np.unique(classifications)
        class_to_code = {cls: i for i, cls in enumerate(unique_classes)}
        code_to_class = {i: cls for cls, i in class_to_code.items()}
        
        # Convertir a códigos
        codes = np.array([class_to_code[cls] for cls in classifications])
        
        # Aplicar filtro de mediana
        from scipy.ndimage import median_filter
        smoothed_codes = median_filter(codes, size=filter_size, mode='nearest')
        
        # Convertir de vuelta a strings
        smoothed = np.array([code_to_class[int(code)] for code in smoothed_codes])
    else:
        # Ya son numéricos
        from scipy.ndimage import median_filter
        smoothed = median_filter(classifications, size=filter_size, mode='nearest')
    
    return smoothed


def validate_csv_format(data, required_columns: List[str]) -> Tuple[bool, str]:
    """
    Valida que un DataFrame tenga las columnas requeridas.
    
    Parámetros:
    -----------
    data : pd.DataFrame
        DataFrame a validar
    required_columns : List[str]
        Lista de nombres de columnas requeridas
    
    Retorna:
    --------
    Tuple[bool, str]
        (es_válido, mensaje_error)
    """
    missing_columns = [col for col in required_columns if col not in data.columns]
    
    if missing_columns:
        return False, f"Columnas faltantes: {', '.join(missing_columns)}"
    
    return True, "OK"


def print_progress_bar(iteration: int, total: int, prefix: str = '', suffix: str = '', 
                       decimals: int = 1, length: int = 50, fill: str = '█'):
    """
    Imprime una barra de progreso en la consola.
    
    Parámetros:
    -----------
    iteration : int
        Iteración actual (0 a total-1)
    total : int
        Total de iteraciones
    prefix : str
        Texto antes de la barra
    suffix : str
        Texto después de la barra
    decimals : int
        Decimales a mostrar en el porcentaje
    length : int
        Longitud de la barra en caracteres
    fill : str
        Carácter de relleno
    """
    percent = ("{0:." + str(decimals) + "f}").format(100 * (iteration / float(total)))
    filled_length = int(length * iteration // total)
    bar = fill * filled_length + '-' * (length - filled_length)
    print(f'\r{prefix} |{bar}| {percent}% {suffix}', end='')
    
    # Imprimir nueva línea al completar
    if iteration == total:
        print()
