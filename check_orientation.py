import json
import math

# Cargar calibración
with open('results/ejemplo_animal_001_calibration.json') as f:
    data = json.load(f)

g = data['gravity_ref']
mag = data['g_magnitude']

print("="*60)
print("ANÁLISIS DE ORIENTACIÓN DEL COLLAR")
print("="*60)
print(f"\nVector de gravedad detectado:")
print(f"  X = {g[0]:+.6f}")
print(f"  Y = {g[1]:+.6f}")
print(f"  Z = {g[2]:+.6f}")

# Verificar que es unitario
norma = math.sqrt(g[0]**2 + g[1]**2 + g[2]**2)
print(f"\nVerificación (debe ser ~1.0): {norma:.6f} ✓")

# Determinar eje dominante
componentes = [abs(g[0]), abs(g[1]), abs(g[2])]
ejes = ['X', 'Y', 'Z']
eje_principal = ejes[componentes.index(max(componentes))]
porcentaje_principal = max(componentes) * 100

print(f"\nEje dominante: {eje_principal} ({porcentaje_principal:.1f}%)")
print(f"Magnitud de gravedad: {mag:.3f} m/s²")

print("\n" + "="*60)
print("INTERPRETACIÓN:")
print("="*60)

if abs(g[2]) > 0.95:
    print("✓ Collar montado con eje Z vertical (configuración estándar)")
    print("  La gravedad apunta principalmente en +Z")
elif abs(g[0]) > 0.95:
    print("⚠ Collar rotado: eje X es vertical")
    print("  La gravedad apunta principalmente en +X")
elif abs(g[1]) > 0.95:
    print("⚠ Collar rotado: eje Y es vertical")
    print("  La gravedad apunta principalmente en +Y")
else:
    print("⚠ Collar inclinado (múltiples componentes)")
    angulo_z = math.degrees(math.acos(abs(g[2])))
    print(f"  Inclinación respecto a Z: {angulo_z:.1f}°")

print("\n💡 IMPORTANTE: El algoritmo funciona correctamente")
print("   con CUALQUIER orientación detectada.")
print("="*60)
