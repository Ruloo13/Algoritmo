# Sistema de Recalibración Adaptativa

## 📋 Resumen

El collar puede moverse durante el día, cambiando la orientación del acelerómetro/giroscopio y afectando la precisión de la clasificación. El sistema de **recalibración adaptativa** detecta estos cambios y recalibra automáticamente la orientación.

## 🔍 Resultados con data_105_128 (24 horas)

### Calibraciones Realizadas

| # | Tiempo | Razón | Desviación | Vector Gravedad |
|---|--------|-------|------------|-----------------|
| 1 | 0.00h | Inicial | 0.00° | [+0.85, -0.48, +0.20] |
| 2 | 6.02h | **Drift detectado** | **33.34°** | [+0.98, +0.08, +0.20] |
| 3 | 12.03h | Programada | 2.58° | [+0.98, +0.12, +0.18] |
| 4 | 18.22h | **Drift detectado** | **16.30°** | [+0.92, +0.37, +0.08] |

### Análisis de Desviación

- **Desviación promedio**: 17.40°
- **Desviación máxima**: 33.34° (a las 6 horas)
- **Desviación mínima**: 2.58° (a las 12 horas)

**Conclusión**: El collar se movió significativamente durante el día. Sin recalibración, la clasificación habría sido progresivamente menos precisa.

## ⚙️ Configuración

### Parámetros en `src/config.py`:

```python
# Recalibración adaptativa
ENABLE_ADAPTIVE_RECALIBRATION = True  # Activar recalibración automática
RECALIBRATION_INTERVAL_HOURS = 6.0    # Recalibrar cada 6 horas
RECALIBRATION_DRIFT_THRESHOLD = 15.0  # Desviación mínima (°) para recalibrar
RECALIBRATION_MIN_STILLNESS = 80.0    # Umbral de quietud para recalibración
```

### Ajustes Recomendados:

| Intervalo | Uso Recomendado |
|-----------|-----------------|
| 4 horas | Animales muy activos, collares flojos |
| 6 horas | **Recomendado general** (balance precisión/costo) |
| 12 horas | Collares ajustados, animales tranquilos |
| 24 horas | Solo para validar estabilidad del collar |

## 🎯 Estrategia de Recalibración

### 1. Búsqueda de Períodos de Quietud

El sistema busca ventanas de 10 segundos donde:
- **Varianza total < 80 miliG²** (animal quieto)
- **Magnitud de gravedad entre 800-1200 miliG** (medición válida)

**Resultado**: 3,418 ventanas válidas encontradas en 24 horas

### 2. Detección de Desviación

Compara el vector de gravedad actual con la referencia:

```
Ángulo = arccos(g_actual · g_referencia)
```

Si `ángulo > 15°` → **Recalibración necesaria**

### 3. Recalibración Automática

Cada 6 horas:
1. Buscar el período de quietud más cercano
2. Calcular nuevo vector de gravedad
3. Detectar desviación vs calibración anterior
4. Si desviación > 15° → **RECALIBRAR**
5. Si desviación < 15° → **Actualizar** (mantener precisión)

## 📊 Impacto en Clasificación

### Sin Recalibración (Orientación fija):
```
T=0h:  Gravedad = [+0.85, -0.48, +0.20] ✓ Correcta
T=6h:  Gravedad = [+0.85, -0.48, +0.20] ✗ Desfasada 33°
T=12h: Gravedad = [+0.85, -0.48, +0.20] ✗ Desfasada 35°
T=18h: Gravedad = [+0.85, -0.48, +0.20] ✗ Desfasada 51°
```

### Con Recalibración Adaptativa:
```
T=0h:  Gravedad = [+0.85, -0.48, +0.20] ✓ Correcta
T=6h:  Gravedad = [+0.98, +0.08, +0.20] ✓ Recalibrada (33° corregido)
T=12h: Gravedad = [+0.98, +0.12, +0.18] ✓ Actualizada (2° ajuste)
T=18h: Gravedad = [+0.92, +0.37, +0.08] ✓ Recalibrada (16° corregido)
```

**Beneficio**: Mantiene precisión durante las 24 horas completas.

## 🔧 Uso en Pipeline

### Opción 1: Pipeline con Recalibración (Próxima implementación)

```python
from src.pipeline_with_recalibration import complete_pipeline_adaptive

results_df = complete_pipeline_adaptive(
    filepath='data/animal_001.csv',
    use_dynamic_calibration=True,
    use_gyro=True,
    enable_recalibration=True,
    recalibration_interval_hours=6.0
)
```

### Opción 2: Recalibración Manual

```python
from src.recalibration import adaptive_recalibration, get_calibration_for_timestamp

# Obtener todas las calibraciones
calibrations = adaptive_recalibration(
    accel_data, 
    timestamps,
    recalibration_interval_hours=6.0
)

# Usar calibración correcta para cada ventana
for window_timestamp in window_timestamps:
    cal = get_calibration_for_timestamp(window_timestamp, calibrations)
    gravity_ref = cal['gravity_ref']
    g_magnitude = cal['g_magnitude']
    
    # Procesar ventana con calibración correcta...
```

## 📈 Períodos de Quietud Encontrados

- **Total**: 3,418 ventanas válidas (56.9 horas totales)
- **Distribución**: Dispersas a lo largo de las 24 horas
- **Calidad**: Varianza < 100 miliG², magnitud válida

Esto permite recalibrar en cualquier momento del día cuando el animal descansa.

## ⚠️ Consideraciones

### Ventajas:
✅ Compensa movimiento del collar automáticamente
✅ Mantiene precisión durante días completos
✅ No requiere intervención manual
✅ Bajo costo computacional (solo busca quietud cada 6h)

### Limitaciones:
⚠️ Requiere períodos de quietud para recalibrar
⚠️ No funciona si el animal nunca descansa
⚠️ Puede fallar con collares muy flojos (movimiento excesivo)

### Soluciones:
- Si no hay quietud: usar calibración anterior (sigue siendo mejor que nada)
- Si collar muy flojo: reducir intervalo a 4 horas
- Si collar ajustado: aumentar intervalo a 12 horas (menor costo)

## 🧪 Pruebas

```bash
# Probar sistema con datos de 24 horas
python test_recalibration.py

# Salida esperada:
# - 4 calibraciones (0h, 6h, 12h, 18h)
# - Desviaciones detectadas
# - Análisis de cambio de orientación
```

## 📚 Referencias

**Archivos implementados:**
- `src/recalibration.py` - Sistema de recalibración adaptativa
- `src/config.py` - Parámetros configurables
- `test_recalibration.py` - Script de prueba y validación

**Funciones principales:**
- `adaptive_recalibration()` - Ejecuta recalibración completa
- `detect_orientation_drift()` - Detecta cambio de orientación
- `find_recalibration_windows()` - Busca períodos de quietud
- `get_calibration_for_timestamp()` - Obtiene calibración válida

---

**Próximo paso**: Integrar en `pipeline.py` para que se ejecute automáticamente en el procesamiento completo.
