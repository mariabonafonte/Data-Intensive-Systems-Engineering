import pandas as pd
import numpy as np

#1.1 Carga los dos ficheros de viajes y únelos en un único DataFrame viajes. 
enero = pd.read_csv("datos/viajes_enero.csv")
febrero = pd.read_csv("datos/viajes_febrero.csv")
viajes = pd.concat([enero,febrero])

# Convierte la columna fecha en fecha, ponla como índice y ordena el DataFrame por el índice.
viajes["fecha"] = pd.to_datetime(viajes["fecha"])
viajes = viajes.set_index("fecha")
viajes =viajes.sort_index()

#  Muestra cuántas filas y columnas tiene cada mes y el DataFrame unido.
print(enero.shape, febrero.shape, viajes.shape) #(177, 8) (143, 8) (320, 7)

#1.2 Muestra los 5 primeros viajes, los 3 últimos, el índice y los nombres de las columnas.
print(viajes.head(5), viajes.tail(3), viajes.index, viajes.columns)


# 1.3 Muestra las estadísticas básicas y el número de valores nulos de cada columna.
print(viajes.describe())
print(viajes.isnull().sum())
# Escribe en un comentario qué problemas ves en los datos. Un retraso de 480min es extremo


#PARTE 2 · Limpieza y columnas nuevas
#2.1 Hay un viaje con un retraso imposible (más de 60 minutos). 
# Muéstralo y sustituye ese valor por un valor nulo usando la etiqueta del índice de ese viaje. 
print(viajes.query("retraso_min>60"))
viajes.at[viajes.query("retraso_min > 60").index[0], "retraso_min"] = np.nan

# ¿Cuántos nulos hay ahora en retraso_min? 9
print(viajes.isnull().sum())


#2.2 Crea el dataframe sin_nulos eliminando las filas con valores nulos 
sin_nulos = viajes.dropna()

# y compara su número de filas con el de viajes. 
print(viajes.shape, sin_nulos.shape) #(320 vs 311)

# • Muestra los viajes sin retraso. ¿De qué líneas son? L01, L02, L04, L05, L08, L09
sin_retraso = viajes[viajes["retraso_min"].isnull()]
print(sin_retraso)

# • Calcula el retraso medio de toda la columna 3.9041800643086817
print(sin_nulos["retraso_min"].mean()) 

# y, recorriendo las líneas con un bucle for, el retraso medio de cada línea.
for linea in np.unique(viajes["id_linea"].dropna()):
  media_linea = viajes.loc[viajes["id_linea"] == linea, "retraso_min"].mean()
  print(f"Línea {linea} -> media retraso_min: {media_linea}")

# • Divide viajes en un trozo por línea, rellena los nulos de cada trozo con la media de su línea,
# vuelve a unir todos los trozos en viajes, ordénalo por fecha y comprueba que ya no quedan
# nulos.
# • Explica en un comentario por qué es mejor rellenar así que con la media de toda la columna.