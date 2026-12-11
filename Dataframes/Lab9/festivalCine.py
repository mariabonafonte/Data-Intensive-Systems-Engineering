from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, DoubleType, DateType
from pyspark.sql.functions import col, lower, trim, to_date, dayofweek, month, when, desc, substring, upper, concat, lit
import pyspark.sql.functions as F

#PARTE 1 · Carga y exploración
#1.1 Crea la SparkSession
spark = SparkSession.builder.appName("Lab9").master("local[*]").getOrCreate()
spark.sparkContext.setLogLevel("ERROR") 

# lee los cuatro ficheros (los CSV dejando que Spark adivine los tipos)
peliculas = spark.read.csv("Datos/peliculas.csv", header=True, inferSchema=True)
ventas_online = spark.read.csv("Datos/ventas_online.csv", header=True, inferSchema=True)
ventas_taquilla = spark.read.csv("Datos/ventas_taquilla.csv", header=True, inferSchema=True)
sesiones = spark.read.json("Datos/sesiones.json")
#Muestra el número de filas de cada uno
print("Películas:", peliculas.count()) #16
print("Ventas online:", ventas_online.count()) #896
print("Ventas taquilla:", ventas_taquilla.count()) #459
# el esquema de sesiones 
sesiones.printSchema()
# y las columnas de los dos ficheros de ventas.
ventas_online.show()
ventas_taquilla.show()


# 1.2 Une las ventas online y las de taquilla con union
ventas_union = ventas_online.union(ventas_taquilla)
# muestra 3 filas cuyo id_venta empiece por “S”.
ventas_union.filter(ventas_union.id_venta.startswith("S")).show(3)
# ¿Qué ha pasado? El id_sesion y el id_venta se han intercambiado, de manera que las filas de ventas_taquilla han quedado mal.
# Vuelve a unirlas de forma correcta en el DataFrame ventas 
ventas = ventas_online.unionByName(ventas_taquilla)
# y comprueba que ya no hay ningún id_venta que empiece por “S”. 
ventas.filter(ventas.id_venta.startswith("S")).show(3)
# Explícalo en un comentario.
#Ahora, al unirlo por nombre, las columnas se han alineado correctamente, y no hay ningún id_venta que empiece por "S" en el DataFrame resultante.

#1.3 Calcula las estadísticas de num_entradas y precio_unitario, 
ventas.describe("num_entradas").show()
ventas.describe("precio_unitario").show()

# muestra los valores distintos de canal y 
ventas.select("canal").distinct().show()

# cuenta los nulos de cada columna de ventas. Escribe en un comentario qué problemas ves.
for c in ventas.columns:
    print(c, ventas.filter(col(c).isNull()).count())
#Hay 9 nulos en precio_unitario, que es el precio de la entrada por lo que hay error ahí


#PARTE 2 · Limpieza 
#2.1 Deja la columna canal con solo tres valores (web, app y taquilla) y cuenta las ventas de cada canal.
ventas = ventas.withColumn("canal", lower(trim(col("canal"))))
ventas.groupBy("canal").count().show()
#app 295, web 601 y taquilla 459

#2.2 Muestra las ventas con 0 entradas (son ventas anuladas) y elimínalas. 
ventas = ventas.filter(col("num_entradas") != 0)
print(ventas.count()) 
# ¿Cuántas ventas quedan? 1352


# 2.3 Rellena los nulos: descuento con el texto “ninguno” y precio_unitario con el precio medio redondeado a 2 decimales. 
media = ventas.agg(F.avg("precio_unitario")).first()[0]
print(media)

ventas =  ventas.fillna({"descuento" : "ninguno", 
               "precio_unitario": round(media,2)})


# Cuenta las ventas de cada tipo de descuento: jubilado:133, ninguno:962, estudiante:257
ventas.groupBy("descuento").count().show()
# y comprueba que no quedan precios nulos.
precio_nulo = ventas.filter(col("precio_unitario") == 0)
print(precio_nulo.count()) #0


# 2.4 En sesiones, la fecha se ha leído como texto: conviértela en fecha. 

sesiones = sesiones.withColumn("fecha", to_date(col("fecha"), "yyyy-MM-dd"))

sesiones.filter(col("fecha").isNotNull()).show()

# Añade también la columna hora_num con la hora como número entero 
# (los dos primeros caracteres de hora). 
sesiones = sesiones.withColumn(
    "hora_num", substring(col("hora"), 1, 2).cast("int")
)
# Muestra el esquema y 3 sesiones.
sesiones.printSchema()
sesiones.show(3)


#PARTE 3 · Columnas nuevas
# 3.1 Añade a ventas la columna importe: número de entradas × precio unitario,
#  con un 20 % de descuento para estudiantes y un 30 % para jubilados, redondeado a 2
# decimales. 
# Registrar 'ventas' como vista temporal para consultarlo con SQL

ventas.createOrReplaceTempView("ventas")

ventas = spark.sql("""
    SELECT *,
        ROUND(
            num_entradas * precio_unitario * CASE
                WHEN descuento = 'estudiante' THEN 0.8
                WHEN descuento = 'jubilado' THEN 0.7
                ELSE 1.0
            END,2) AS importe
    FROM ventas
""")

# Muestra 5 ventas y calcula el total recaudado. 
ventas.show(5)
total_importe = ventas.agg(F.sum("importe")).first()[0]
print(total_importe)

# Calcula también el total recaudado con una sola consulta SQL (sin usar la columna importe) 
# y comprueba que coincide.

total_sql = spark.sql("""
    SELECT
        ROUND(
            SUM(
                num_entradas * precio_unitario * CASE
                    WHEN descuento = 'estudiante' THEN 0.8
                    WHEN descuento = 'jubilado' THEN 0.7
                    ELSE 1.0
                END),2) AS total_recaudado
    FROM ventas
""").first()[0]

print(total_sql)
print(round(total_importe, 2) == total_sql) #TRUE

#3.2 Añade a peliculas la columna ficha, con el título en mayúsculas, un guion y el  director 
# (por ejemplo, MAR DE FONDO - Andrés Calvo), 
peliculas = peliculas.withColumn(
    "ficha",
    concat(
        upper(trim(col("titulo"))),
        lit(" - "),
        trim(col("director")),
    ),
)  

# y la columna larga, que valga true si la película dura 120 minutos o más. 
peliculas = peliculas.withColumn(
    "larga", 
    when(col("duracion_min")>=120, True).otherwise(False)

)

# Muestra la ficha, la duración y larga de todas las películas.
peliculas.select("ficha", "duracion_min", "larga").show()




