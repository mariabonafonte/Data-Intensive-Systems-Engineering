from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, DoubleType, DateType
from pyspark.sql.functions import col, lower, trim, to_date, dayofweek, month, when, desc
import pyspark.sql.functions as F

spark = SparkSession.builder.appName("Lab8").master("local[*]").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

esquema = StructType([
    StructField("id_alquiler", StringType()),
    StructField("id_usuario", StringType()),
    StructField("estacion_origen", StringType()),
    StructField("estacion_destino", StringType()),
    StructField("fecha", DateType()),
    StructField("hora", IntegerType()),
    StructField("duracion_min", IntegerType()),
    StructField("distancia_km", DoubleType()),
    StructField("tipo_bici", StringType())
])

marzo = spark.read.option("header", "true").schema(esquema).csv("Datos/alquileres_marzo.csv")
abril = spark.read.option("header", "true").schema(esquema).csv("Datos/alquileres_abril.csv")

alquileres = marzo.union(abril)
#spark es lazy, no se ejecuta hasta que se realiza una acción
print(marzo.count(), abril.count(), alquileres.count())

estaciones = spark.read.csv("Datos/estaciones.csv", header=True, inferSchema=True)
usuarios = spark.read.csv("Datos/usuarios.csv", header=True, inferSchema=True)

alquileres.printSchema()
estaciones.printSchema()
usuarios.printSchema()

alquileres.describe("duracion_min", "distancia_km").show()
alquileres.select("tipo_bici").distinct().show()

for columna in alquileres.columns:
    print(columna, alquileres.filter(col(columna).isNull()).count())

#PARTE 2 · Limpieza (hecho en clase)
#2.1 Muestra identificador, fecha y duración de los alquileres de más de 300 minutos (son bicis que no se anclaron bien). Elimínalos de alquileres, pero
#¿Cuántas filas quedan? ¿Qué pasaría si filtraras solo con duracion_min <= 300? 597
alquileres.filter(col("duracion_min") > 300) \
    .select("id_alquiler", "fecha", "duracion_min").show()

alquileres = alquileres.filter((col("duracion_min") <= 300) | col("duracion_min").isNull())

print(alquileres.count())

#2.2 Arregla la columna tipo_bici para que solo tenga dos valores y cuenta cuántos alquileres hay de cada tipo.
alquileres = alquileres.withColumn("tipo_bici", lower(trim(col("tipo_bici"))))
alquileres.groupBy("tipo_bici").count().show()
#eléctrica: 253 y mecánica: 344

usuarios =usuarios.withColumn("fecha_alta", to_date(col("fecha_alta"), "dd/MM/yyyy"))
usuarios.printSchema()
usuarios.show(3)

print(alquileres.count(),alquileres.dropna().count()) #597 581

media_dist = alquileres.agg(F.avg("distancia_km")).first()[0]
media_dur = alquileres.agg(F.avg("duracion_min")).first()[0]
print(media_dist, media_dur)

alquileres = alquileres.fillna({"distancia_km": round(media_dist,2), #2 decimales
                                "duracion_min": int(media_dur)}) #entero


print(alquileres.filter(col("distancia_km").isNull()).count(), 
      alquileres.filter(col("duracion_min").isNull()).count())#0 0

print("Usuarios sin edad:", usuarios.filter(col("edad").isNull()).count()) #Usuarios sin edad: 4

#PARTE 3 · Columnas nuevas
#3.1 hay que usar las funciones dayofweek y month de pyspark.sql.functions

alquileres = alquileres.withColumn("dia_semana", dayofweek("fecha")) \
                       .withColumn("mes", month("fecha"))
alquileres.groupBy("mes").count().show() #mes 3: count 308, mes 4: count 289
alquileres.orderBy("mes").show(5)

#3.2 con el WHEN de la api o con el case WHEN de sql 
alquileres = alquileres.withColumn("franja", 
                                   when(col("hora") < 12, "mañana")
                                   .when(col("hora") < 20, "tarde")
                                   .otherwise("noche"))
alquileres.groupBy("franja").count().show() #mañana: 180, tarde: 313, noche: 104

alquileres.createOrReplaceTempView("alquileres")

spark.sql("""
    SELECT CASE WHEN hora < 12 THEN 'mañana'
                WHEN hora < 20 THEN 'tarde'
                ELSE 'noche' 
            END AS franja_sql,
            COUNT(*) AS n
    FROM alquileres
    GROUP BY franja_sql
""").show()

#3.3
alquileres = alquileres.withColumn("velocidad_kmh",
                                    F.round((col("distancia_km") / col("duracion_min"))/60, 1)).\
                                        withColumn("coste", F.round(
                                            when(col("tipo_bici") == "eléctrica", col("duracion_min") * 0.06)
                                            .otherwise(col("duracion_min") * 0.03), 2))

alquileres.orderBy(desc("velocidad_kmh")).select(
    "id_alquiler", "tipo_bici", "distancia_km", "duracion_min", "velocidad_kmh", "coste"
    ). show(5)

# ## PARTE 4 · Consultas con API y SQL
#4.1 alquileres bici +5km 
alquileres.createOrReplaceTempView("alquileres") #Sirve para hacer consultas SQL en el dataframe
api_5km = alquileres.filter((col("tipo_bici") == "eléctrica") 
                        & (col("distancia_km") > 5)
                        & (col("franja") == "tarde"))
print(api_5km.count()) #29

sql_5km = spark.sql("""
    SELECT * FROM alquileres
    WHERE tipo_bici = 'eléctrica' 
    AND franja = 'tarde'
    AND distancia_km > 5
""")
print(sql_5km.count()) #29

#4.2
ida_vuelta = alquileres.filter(col("estacion_origen") == col("estacion_destino"))
print(ida_vuelta.count()) # 108
ida_vuelta.select("estacion_origen", "distancia_km", "duracion_min").show(5)

ida_vuelta_sql = spark.sql("""
    SELECT estacion_origen, distancia_km, duracion_min
    FROM alquileres
    WHERE estacion_origen = estacion_destino
""")
ida_vuelta_sql.show(5)

#4.3
alquileres_largos = alquileres.filter(col("dia_semana").isin(1, 7)).\
    orderBy(desc("duracion_min")).\
    limit(5).\
     select("id_alquiler", "fecha", "duracion_min", "distancia_km").show

sql_largos = spark.sql("""
    SELECT id_alquiler, fecha, duracion_min, distancia_km
    FROM alquileres
    WHERE dia_semana IN (1, 7) 
    ORDER BY duracion_min DESC
    LIMIT 5
""").show()
#hicimos el dayofweek antes y pone 7 sabado y 1 domingo.


#PARTE 5 · Combinar DataFrames
#5.1 MUY PROBABLE EN EL EXAMEN
con_origen = alquileres.join(estaciones, alquileres.estacion_origen == estaciones.id_estacion, "left")
con_origen.select("id_alquiler", "estacion_origen", "nombre", "distrito").show(5)


destino_desconocido = alquileres.join(estaciones, alquileres.estacion_destino == 
                                      estaciones.id_estacion, "left").\
                                      filter(col("id_estacion").isNull())
print(destino_desconocido.count()) # 5
destino_desconocido.select("id_alquiler", "estacion_destino").show()


#5.2
estaciones_sin_alquiler = estaciones.join(alquileres, 
                                          alquileres.estacion_origen == estaciones.id_estacion,
                                          "left").\
                                          filter(col("id_alquiler").isNull()).\
                                          select("id_estacion", "nombre", "distrito")
estaciones_sin_alquiler.show()

#CON SQL
estaciones.createOrReplaceTempView("estaciones")
spark.sql("""
    SELECT e.id_estacion, e.nombre, e.distrito
    FROM estaciones e
    LEFT JOIN alquileres a ON (e.id_estacion = a.estacion_origen)
    WHERE a.id_alquiler IS NULL
""").show()

#5.3
completo = con_origen.join(usuarios, "id_usuario", "inner")
print(con_origen.count(), usuarios.count(), completo.count()) #597 80 592

#PARTE 6 · Agregaciones y Resultados

#6.1
por_distrito = completo.groupBy("distrito").\
    agg(F.count("*").alias("alquileres"),
        F.round(F.avg("duracion_min"), 1).alias("duracion_media"),
        F.round(F.sum("distancia_km"), 1).alias("km_totales"),
        orderBy(desc(alquileres))).show()

con_origen.createGlobalTempView
spark.sql("""
    SELECT distrito, COUNT(*) AS alquileres,
           ROUND(AVG(duracion_min), 1) AS duracion_media,
           ROUND(SUM(distancia_km), 1) AS km_totales
    FROM con_origen
    GROUP BY distrito
    ORDER BY alquileres DESC
""").show()

#6.2

completo.groupBy("tipo_abono", "tipo_bici").\
    agg(F.count("*").alias("n"),
        F.round(F.avg("coste"), 1).alias("coste_medio"),
        orderBy("tipo_abono", "tipo_bici")).show()

#6.3
spark.sql("""
    SELECT nombre, COUNT(*) AS salidas,
    FROM con_origen
    GROUP BY nombre
    HAVING COUNT(*) > 50
    ORDER BY salidas DESC
""").show(truncate=False)