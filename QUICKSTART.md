# Guía de Inicio Rápido

## 🚀 Instalación y Primera Ejecución

### 1. Ejecutar setup automático

```powershell
.\setup.ps1
```

Esto instalará todo automáticamente y generará datos de ejemplo.

### 2. Probar con datos de ejemplo

```powershell
python main.py data/raw/ejemplo_animal_001.csv
```

Esto procesará el archivo de ejemplo y generará resultados en `results/`.

### 3. Revisar resultados

Abre los archivos generados:
- `results/ejemplo_animal_001_results.csv` - Clasificaciones detalladas
- `results/ejemplo_animal_001_summary.txt` - Resumen estadístico
- `results/ejemplo_animal_001_calibration.json` - Parámetros de calibración

---

## 📊 Usar con Tus Propios Datos

### Paso 1: Verificar formato del CSV

Tu CSV debe tener estas columnas (los nombres pueden variar):

```csv
timestamp,accel_x,accel_y,accel_z
0.0,0.12,0.34,-9.78
0.02,0.15,0.31,-9.80
...
```

### Paso 2: Ajustar nombres de columnas (si es necesario)

Si tus columnas tienen nombres diferentes, edita `src/config.py`:

```python
# Cambiar estos valores según tu CSV
CSV_COLUMN_TIMESTAMP = 'timestamp'  # o 'time', 'Time', etc.
CSV_COLUMN_ACCEL_X = 'accel_x'      # o 'ax', 'AccelX', etc.
CSV_COLUMN_ACCEL_Y = 'accel_y'      # o 'ay', 'AccelY', etc.
CSV_COLUMN_ACCEL_Z = 'accel_z'      # o 'az', 'AccelZ', etc.
```

### Paso 3: Copiar archivo a data/raw/

```powershell
Copy-Item "C:\ruta\a\tu\archivo.csv" -Destination "data\raw\"
```

### Paso 4: Procesar

```powershell
python main.py data/raw/tu_archivo.csv
```

---

## ⚙️ Ajuste de Parámetros

### Si la clasificación no es correcta:

1. **Verificar frecuencia de muestreo**

   Edita `src/config.py`:
   ```python
   SAMPLE_RATE = 50  # Cambiar según tu sensor (ej: 25, 50, 100)
   ```

2. **Ajustar umbrales**

   Los umbrales están en `src/config.py`. Por ejemplo, para hacer la detección de RESTING más sensible:
   
   ```python
   # Aumentar el umbral para detectar más RESTING
   THRESHOLD_RESTING_VAR = 0.08  # era 0.05
   ```

3. **Usar calibración dinámica (RECOMENDADO)**

   ```powershell
   python main.py data/raw/tu_archivo.csv  # Usa calibración por defecto
   ```

   Para desactivarla:
   ```powershell
   python main.py data/raw/tu_archivo.csv --no-dynamic
   ```

---

## 🔍 Validación con Video

Si tienes video y quieres validar las clasificaciones:

### 1. Crear anotaciones manuales

Crea un archivo JSON con timestamps y comportamientos:

```json
{
  "0.0": "RESTING",
  "10.5": "GRAZING",
  "25.3": "WALKING",
  "45.0": "RUMINATING"
}
```

Guárdalo como `data/raw/tu_archivo_annotations.json`

### 2. Ejecutar validación

```python
from src.pipeline import complete_pipeline
from src.validation import interactive_threshold_tuning
import json

# Procesar
results_df, _, _ = complete_pipeline('data/raw/tu_archivo.csv')

# Cargar anotaciones
with open('data/raw/tu_archivo_annotations.json') as f:
    annotations = json.load(f)
    annotations = {float(k): v for k, v in annotations.items()}

# Validar
aligned = interactive_threshold_tuning(results_df, annotations)

# Ver accuracy
print(f"Accuracy: {aligned['correct'].mean():.2%}")
```

---

## 🐛 Problemas Comunes

### "Import numpy could not be resolved"

```powershell
pip install numpy pandas scikit-learn scipy matplotlib seaborn
```

### "Animal no está quieto durante calibración"

- El algoritmo buscará automáticamente una ventana quieta
- Si persiste, asegúrate de que los primeros segundos del CSV tengan al animal en reposo

### Clasificaciones todas iguales

- Verificar que `SAMPLE_RATE` esté correcto
- Verificar que las columnas estén bien mapeadas
- Verificar que las unidades sean correctas (m/s² o g)

### Python no encontrado

Instalar Python desde [python.org](https://www.python.org/downloads/) (versión 3.8 o superior)

---

## 📝 Comandos Útiles

```powershell
# Ver ayuda completa
python main.py --help

# Procesar múltiples archivos
python main.py data/raw/*.csv

# Cambiar directorio de salida
python main.py data/raw/archivo.csv --output resultados_experimento1

# Modo verbose (más información)
python main.py data/raw/archivo.csv -v

# Sin calibración dinámica
python main.py data/raw/archivo.csv --no-dynamic

# Cambiar parámetros de ventana
python main.py data/raw/archivo.csv --sample-rate 100 --window-size 512
```

---

## 📚 Documentación Completa

Lee `README.md` para documentación detallada sobre:
- Algoritmo completo
- Todas las opciones de configuración
- Formato de salidas
- API programática
- Y más...

---

## ✅ Checklist de Primera Ejecución

- [ ] Ejecutar `.\setup.ps1`
- [ ] Probar con ejemplo: `python main.py data/raw/ejemplo_animal_001.csv`
- [ ] Verificar que se generaron archivos en `results/`
- [ ] Revisar `results/ejemplo_animal_001_summary.txt`
- [ ] Preparar tu CSV con el formato correcto
- [ ] Ajustar nombres de columnas en `src/config.py` si es necesario
- [ ] Procesar tu archivo: `python main.py data/raw/tu_archivo.csv`
- [ ] Revisar resultados y ajustar umbrales si es necesario
