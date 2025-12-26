"""
Comparar GPS entre dos datasets
"""
import pandas as pd

df1 = pd.read_csv('data/raw/data_gps/data_105_128_gps.csv')
df2 = pd.read_csv('data/raw/data_gps/data_129_152_gps.csv')

print("Dataset 105-128:")
print(f"  Muestras: {len(df1):,}")
print(f"  Primeras coords: lat={df1.iloc[0]['latitude']:.6f}, lon={df1.iloc[0]['longitude']:.6f}")
print(f"  Últimas coords: lat={df1.iloc[-1]['latitude']:.6f}, lon={df1.iloc[-1]['longitude']:.6f}")
print()

print("Dataset 129-152:")
print(f"  Muestras: {len(df2):,}")
print(f"  Primeras coords: lat={df2.iloc[0]['gps_Lat']:.6f}, lon={df2.iloc[0]['gps_Long']:.6f}")
print(f"  Últimas coords: lat={df2.iloc[-1]['gps_Lat']:.6f}, lon={df2.iloc[-1]['gps_Long']:.6f}")
