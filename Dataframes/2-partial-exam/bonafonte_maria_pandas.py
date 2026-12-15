# Examen práctico · Tema 3 · PARTE A · DataFrames de pandas (3 puntos)
# Estudiante:
# Entrega este fichero renombrado como apellido_nombre_pandas.py
# Cada apartado debe imprimir su resultado (print) para que se pueda corregir ejecutando el fichero.

import numpy as np
import pandas as pd

#A1 (0,75) Lee los tres ficheros CSV. 
enero = pd.read_csv("datos/produccion_enero.csv")
febrero = pd.read_csv("datos/produccion_febrero.csv")
lineas = pd.read_csv("datos/lineas.csv")

#Une los lotes de enero y febrero en un único DataFrame produccion
produccion = pd.concat([enero, febrero], ignore_index=True)
#Pon la columna fecha como índice y ordena el DataFrame por el índice
produccion["fecha"] = pd.to_datetime(produccion["fecha"])
produccion = produccion.set_index("fecha").sort_index()

# Muestra cuántas filas y columnas tienen los tres ficheros y produccion,
# y sus 5 primeras filas.
print(enero.shape, febrero.shape, lineas.shape)
print(enero.columns, febrero.columns, lineas.columns, produccion.columns)
print(produccion.head(5))

#A2 (0,75) La columna consumo_kwh tiene valores nulos. 
print(produccion.isnull().sum())
print(produccion["consumo_kwh"].mean())

produccion = produccion.fillna(produccion["consumo_kwh"].mean())
print(produccion.isnull().sum())

#Divide produccion en un trozo por línea, rellena los nulos de cada trozo con
# la media de ese trozo, vuelve a unir todos los trozos en produccion y ordénalo por
# fecha. Muestra el número de nulos de cada columna antes y después
#trozos = [df[:3], df[3:7], df[7:]]
#pd.concat(trozos)

#A3 (0,75) Convierte la fecha del índice en una columna normal y
produccion = produccion.reset_index()

#  crea completo añadiendo a cada lote los datos de su línea,
completo = pd.merge(produccion, lineas, on='id_linea', how='left', indicator=True)
print(completo.head())

print(completo["id_linea"].value_counts())

# ¿Cuántos lotes son de una línea que no está en el catálogo?  Salen 4 de la linea L07 y no esta en el catalogo 
# ¿Qué línea es? la linea L07 no esta en el catalogo 



# Añade a completo la columna horas: las horas que ha
# tardado la línea en fabricar el lote (unidades entre capacidad_hora), redondeada a 2
# decimales.
s1 = round(completo["unidades"]/completo["capacidad_hora"],2)
completo["horas"] = s1
print(completo.head())
# A4 (0,75) Escribe con pandas el equivalente de esta consulta SQL sobre produccion y
# muestra el resultado:
# SELECT id_linea, SUM(defectuosas) FROM produccion GROUP BY id_linea HAVIN
# G SUM(defectuosas) > 1500
