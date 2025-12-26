# Clasificador de Comportamiento Animal 🐄

Sistema completo de clasificación de comportamientos de animales basado en datos de acelerómetro y giroscopio.

## 🎯 Comportamientos Detectados

- **RESTING**: Descanso/hechada
- **RUMINATING**: Rumia
- **GRAZING**: Pastoreo/comiendo
- **WALKING**: Caminata
- **OTHER**: Otros comportamientos

## 📋 Características

- ✅ **Calibración automática en 2 fases**:
  - Fase 1: Calibración de orientación estática
  - Fase 2: Calibración dinámica de intensidad
- ✅ **Descomposición de movimiento**: Separa componentes vertical y horizontal
- ✅ **Dos estrategias de clasificación**:
  - Umbrales absolutos (sin calibración)
  - Umbrales relativos (con calibración - RECOMENDADO)
- ✅ **Validación con métricas**: Comparación con anotaciones manuales
- ✅ **Configuración flexible**: Todos los parámetros son ajustables
- ✅ **Procesamiento batch**: Procesa múltiples archivos

## 🚀 Instalación

### 1. Clonar o descargar el proyecto

```powershell
cd C:\Users\lucia\Trabajo\Acelerometro\app
```

### 2. Crear entorno virtual (recomendado)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Instalar dependencias

```powershell
pip install -r requirements.txt
```

## 📊 Formato del CSV de Entrada

Tu archivo CSV debe contener las siguientes columnas:

```csv
timestamp,accel_x,accel_y,accel_z
0.0,0.12,0.34,-9.78
0.02,0.15,0.31,-9.80
0.04,0.11,0.35,-9.76
...
```

**Columnas requeridas** (configurables en `src/config.py`):
- `timestamp`: Marca temporal (segundos, milisegundos, o formato datetime)
- `accel_x`: Aceleración en eje X (en m/s² o g)
- `accel_y`: Aceleración en eje Y
- `accel_z`: Aceleración en eje Z

**Nota**: Si tus columnas tienen nombres diferentes, modifica las constantes `CSV_COLUMN_*` en `src/config.py`.

## 💻 Uso

### Uso Básico

Procesar un archivo con calibración dinámica (recomendado):

```powershell
python main.py data/raw/animal_001.csv
```

### Opciones Avanzadas

Sin calibración dinámica (usa umbrales absolutos):

```powershell
python main.py data/raw/animal_001.csv --no-dynamic
```

Especificar directorio de salida:

```powershell
python main.py data/raw/animal_001.csv --output results/experimento1
```

Procesar múltiples archivos:

```powershell
python main.py data/raw/*.csv
```

Cambiar parámetros de ventana:

```powershell
python main.py data/raw/animal_001.csv --sample-rate 100 --window-size 512
```

Ver todas las opciones:

```powershell
python main.py --help
```

## 🔧 Uso Programático

También puedes usar el módulo desde Python:

```python
from src.pipeline import complete_pipeline

# Procesar archivo
results_df, gravity_ref, intensity_params = complete_pipeline(
    filepath='data/raw/animal_001.csv',
    use_dynamic_calibration=True,
    save_results=True
)

# Ver resumen
print(results_df['behavior'].value_counts())

# Ver features de una ventana
print(results_df[['timestamp', 'behavior', 'var_total', 'ratio_vert_horiz']].head())
```

## 📁 Estructura del Proyecto

```
app/
├── main.py                 # Script principal ejecutable
├── requirements.txt        # Dependencias
├── README.md              # Esta documentación
│
├── src/                   # Código fuente
│   ├── __init__.py
│   ├── config.py          # Configuración y parámetros
│   ├── utils.py           # Utilidades generales
│   ├── calibration.py     # Calibración (Fase 1 y 2)
│   ├── processing.py      # Descomposición y features
│   ├── classifier.py      # Clasificadores
│   ├── pipeline.py        # Pipeline completo
│   └── validation.py      # Validación y métricas
│
├── data/
│   ├── raw/               # CSVs originales (poner aquí tus datos)
│   └── processed/         # Datos procesados
│
├── results/               # Resultados del procesamiento
│   ├── *_results.csv      # Clasificaciones por ventana
│   ├── *_calibration.json # Parámetros de calibración
│   └── *_summary.txt      # Resumen estadístico
│
└── notebooks/             # Notebooks de análisis (opcional)
```

## ⚙️ Configuración de Parámetros

Todos los parámetros son configurables en `src/config.py`:

### Parámetros de Muestreo
```python
SAMPLE_RATE = 50          # Hz - Frecuencia de muestreo
WINDOW_SIZE = 256         # muestras (~5 segundos)
WINDOW_OVERLAP = 0        # muestras de solapamiento
```

### Calibración
```python
CALIBRATION_ORIENTATION_SAMPLES = 500  # primeros 10 segundos
CALIBRATION_INTENSITY_DURATION = 7200  # 2 horas
STILLNESS_THRESHOLD = 0.1             # varianza máxima para "quieto"
```

### Umbrales de Clasificación

**Umbrales Absolutos** (sin calibración):
```python
THRESHOLD_RESTING_VAR = 0.05
THRESHOLD_RUMINATING_VAR_MAX = 0.15
THRESHOLD_GRAZING_VAR_VERT = 0.3
THRESHOLD_WALKING_VAR = 0.5
```

**Umbrales Relativos** (con calibración - RECOMENDADO):
```python
RELATIVE_RESTING_FACTOR = 1.5
RELATIVE_RUMINATING_MIN = 1.5
RELATIVE_RUMINATING_MAX = 3.0
RELATIVE_GRAZING_MIN = 0.7
RELATIVE_WALKING_FACTOR = 0.6
```

## 📈 Salidas del Programa

### 1. Archivo de Resultados (*_results.csv)

CSV con clasificaciones por ventana:

| timestamp | behavior | var_total | var_vertical | var_horizontal | ratio_vert_horiz | ... |
|-----------|----------|-----------|--------------|----------------|------------------|-----|
| 0.0 | RESTING | 0.023 | 0.012 | 0.011 | 1.09 | ... |
| 5.12 | GRAZING | 0.456 | 0.389 | 0.067 | 5.81 | ... |
| 10.24 | WALKING | 0.892 | 0.234 | 0.658 | 0.36 | ... |

### 2. Parámetros de Calibración (*_calibration.json)

```json
{
  "gravity_ref": [0.0234, 0.0156, 0.9997],
  "g_magnitude": 9.8123,
  "intensity_params": {
    "baseline_var": 0.0234,
    "grazing_var": 0.3456,
    "walking_var": 0.7890
  }
}
```

### 3. Resumen Estadístico (*_summary.txt)

```
============================================================
RESUMEN DE CLASIFICACIÓN
============================================================
Archivo: data/raw/animal_001.csv
Total de ventanas: 720
Duración: 3600.0 seg
Comportamiento más común: GRAZING

Distribución:
  GRAZING: 450 (62.5%)
  WALKING: 120 (16.7%)
  RESTING: 80 (11.1%)
  RUMINATING: 50 (6.9%)
  OTHER: 20 (2.8%)
```

## 🔬 Algoritmo

### Fase 1: Calibración de Orientación

1. Toma primeros 10-20 segundos (animal debe estar quieto)
2. Calcula vector de gravedad promedio
3. Normaliza a vector unitario
4. Define sistema de coordenadas del collar

### Fase 2: Calibración Dinámica

1. Analiza primeras 1-2 horas de datos
2. Detecta automáticamente períodos de:
   - Baja actividad (reposo/rumia)
   - Actividad moderada (pastoreo)
   - Alta actividad (caminata)
3. Calcula valores de referencia para normalización

### Procesamiento de Ventanas

Para cada ventana de ~5 segundos:

1. **Descomposición**:
   - Remueve componente estática de gravedad
   - Calcula componente vertical (arriba/abajo)
   - Calcula componente horizontal (perpendicular)
   - Calcula magnitud total

2. **Extracción de Features**:
   - Varianzas (var_vertical, var_horizontal, var_total)
   - Medias (mean_vertical, mean_horizontal, mean_total)
   - Ratios (ratio_vert_horiz)
   - Features normalizadas (si hay calibración dinámica)

3. **Clasificación**:
   - Aplica reglas basadas en umbrales
   - Retorna comportamiento clasificado

## 🧪 Validación

Para validar el algoritmo con anotaciones manuales:

```python
from src.validation import interactive_threshold_tuning

# Crear diccionario de anotaciones
annotations = {
    0.0: 'RESTING',
    10.5: 'GRAZING',
    25.3: 'WALKING',
    # ...
}

# Validar
aligned_df = interactive_threshold_tuning(results_df, annotations)
```

Esto genera:
- Matriz de confusión
- Métricas de precisión, recall, F1-score
- Análisis de errores por clase
- Sugerencias de ajuste

## 🎓 Requisitos del Sistema

- Python 3.8 o superior
- Windows 10/11 con PowerShell
- 4 GB RAM mínimo (8 GB recomendado para archivos grandes)
- Espacio en disco: ~500 MB para el proyecto + espacio para datos

## 📝 Notas Importantes

### Montaje del Collar
- El collar debe estar bien ajustado al animal
- Durante calibración inicial, el animal debe estar quieto
- La orientación del collar debe ser consistente entre animales

### Datos de Entrada
- Frecuencia de muestreo recomendada: 50-100 Hz
- Duración mínima para calibración: 10 minutos
- Duración recomendada para calibración: 2 horas
- Unidades: m/s² o g (configurar en config.py)

### Ajuste de Umbrales
- Los umbrales por defecto son estimaciones iniciales
- Ajustar según tus datos específicos en `src/config.py`
- Usar validación con video para optimizar umbrales
- Los umbrales relativos (con calibración) son más robustos

## 🐛 Solución de Problemas

### Error: "Columnas faltantes"
- Verificar nombres de columnas en tu CSV
- Modificar `CSV_COLUMN_*` en `src/config.py`

### "Animal no está quieto durante calibración"
- El algoritmo buscará automáticamente una ventana quieta
- Si persiste, verificar montaje del collar
- Considerar grabar primeros segundos con animal en reposo

### Clasificaciones incorrectas
- Verificar que la calibración se hizo correctamente
- Ajustar umbrales en `src/config.py`
- Usar validación con anotaciones manuales
- Considerar usar calibración dinámica (recomendado)

### Errores de instalación
```powershell
# Actualizar pip
python -m pip install --upgrade pip

# Reinstalar dependencias
pip install -r requirements.txt --force-reinstall
```

## 📞 Soporte

Para dudas o problemas:
1. Revisar esta documentación
2. Verificar configuración en `src/config.py`
3. Revisar mensajes de error en consola
4. Usar modo verbose: `python main.py archivo.csv -v`

## 📄 Licencia

Este proyecto es código propietario para clasificación de comportamiento animal.

---

**Versión**: 1.0.0  
**Fecha**: Diciembre 2025  
**Autor**: Sistema de Clasificación de Comportamiento Animal
