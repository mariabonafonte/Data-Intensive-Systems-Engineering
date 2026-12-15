# Examen práctico · Tema 3 · PARTE B · DataFrames de Spark (3 puntos)
# Estudiante:
# Entrega este fichero renombrado como apellido_nombre_spark.py
# Cada apartado debe mostrar su resultado (show, print...) para que se pueda corregir ejecutando el fichero.

import os
import sys

# Si hay varios Python instalados, que Spark use el mismo que ejecuta este programa
os.environ["PYSPARK_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, DoubleType, DateType
from pyspark.sql.functions import col, lower, to_date
import pyspark.sql.functions as F

spark = (SparkSession.builder
.appName("examen") # nombre de la aplicación
.master("local[*]") # en local, usando todos los núcleos
.getOrCreate()) # crea (o reutiliza) la sesión
spark.sparkContext.setLogLevel("ERROR") # solo mostrar errores, no avisos



#B1 (0,75) Lee produccion_enero.csv con un esquema definido a mano. 

#id_lote,fecha,id_linea,turno,unidades,defectuosas,consumo_kwh
esquema = StructType([
    StructField("id_lote", StringType()),
    StructField("fecha", DateType()),
    StructField("id_linea", StringType()),
    StructField("turno", StringType()),
    StructField("unidades", IntegerType()),
    StructField("defectuosas", IntegerType()),
    StructField("consumo_kwh", DoubleType())
])
enero = spark.read.option("header", "true").schema(esquema).csv("datos/produccion_enero.csv")
febrero = spark.read.csv("datos/produccion_febrero.csv", header=True, inferSchema=True)
lineas = spark.read.csv("datos/lineas.csv", header=True, inferSchema=True)

produccion = enero.unionByName(febrero)

print(enero.count(), febrero.count(), lineas.count(), produccion.count())
produccion.printSchema()
lineas.printSchema()

# B2 (0,75) Limpieza de los datos:
# a) En lineas, comprueba que todas las columnas tienen el tipo que deben tener,
#  realice las conversions que sean necesarias y muestra el esquema y el contenido de lineas.
print(lineas.dtypes)
#lineas = lineas.to_date(col("fecha_instalacion"), "dd/MM/yyyy")
lineas = lineas.withColumn("fecha_instalacion", to_date(col("fecha_instalacion"), "dd/MM/yyyy"))
print(lineas.dtypes)
lineas.printSchema()
lineas.show()

# b) Cuenta los nulos de consumo_kwh en produccion y rellénalos con la media
# de la columna, redondeada a 1 decimal. Comprueba que ya no quedan nulos. 
print(produccion.filter(col("consumo_kwh").isNull()).count()) #9
media = produccion.agg(F.avg("consumo_kwh")).first()[0]
print(media)
produccion = produccion.fillna({"consumo_kwh":  round(media, 1)})
print(produccion.filter(col("consumo_kwh").isNull()).count()) #0

# B3 (0,75) Muestra los valores distintos de la columna turno. Añade a produccion la
# columna turno_limpio, con el turno escrito todo en minúsculas, y cuenta cuántos
# lotes hay de cada turno.
produccion.select("turno").distinct().show()

produccion = produccion.withColumn("turno_limpio", lower(col("turno")))
produccion.groupBy("turno_limpio").count().show()

 
# B4 (0,75) ¿Qué línea del catálogo no ha fabricado ningún lote? Muestra su identificador, su nombre y su planta
#L06|Paletizado|  Este
completo = lineas.join(produccion, on="id_linea", how="left")
completo.show()
sin_lote = completo.filter(col("turno").isNull())
sin_lote.select("id_linea", "nombre", "planta").show()
