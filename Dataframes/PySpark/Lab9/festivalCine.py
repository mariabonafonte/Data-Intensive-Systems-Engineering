from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, DoubleType, DateType
from pyspark.sql.functions import col, lower, trim, to_date, dayofweek, month, when, desc, substring, upper, concat, lit, datediff
import pyspark.sql.functions as F

#PARTE 1 · Carga y exploración
#1.1 
from pyspark.sql import SparkSession
spark = (SparkSession.builder.appName("Lab9").master("local[*]") .getOrCreate())
spark.sparkContext.setLogLevel("ERROR") # solo mostrar errores, no avisos
# lee los cuatro ficheros (los CSV dejando que Spark adivine los tipos). 
online = spark.read.csv("Datos/ventas_online.csv", header=True, inferSchema=True)
taquilla = spark.read.csv("Datos/ventas_taquilla.csv", header=True, inferSchema=True)
sesiones = spark.read.json("Datos/sesiones.json")
peliculas = spark.read.csv("Datos/peliculas.csv", header=True, inferSchema=True)

# Muestra el número de filas de cada uno, el esquema de sesiones y 
print(online.count(), taquilla.count(), sesiones.count(), peliculas.count())
#896 459 29 16
# las columnas de los dos ficheros de ventas.
print(online.columns, taquilla.columns)

#1.2 Une las ventas online y las de taquilla con union
ventas_mal = online.union(taquilla)
#  y muestra 3 filas cuyo id_venta empiece por “S”. ¿Qué ha pasado? Que se han unido mas los dos ficheros y estan los id_venta e id_sesion intercambiados. 
ventas_mal.filter(col("id_venta").startswith("S")).show(3)

# Vuelve a unirlas de forma correcta en el DataFrame ventas 
ventas = online.unionByName(taquilla)
# y comprueba que ya no hay ningún id_venta que empiece por “S”.
ventas.filter(col("id_venta").startswith("S")).show()
#Explícalo en un comentario: Al uniurse por nombre la unión se ha hecho de forma correcta y, por tanto, no hay ningun id_venta q empeize con S. 

#1.3 Calcula las estadísticas de num_entradas y precio_unitario, 
ventas.describe("num_entradas", "precio_unitario").show()

# muestra los valores distintos de canal 
ventas.select("canal").distinct().show()

# y cuenta los nulos de cada columna de ventas. 
for c in ventas.columns:
    print(c, ventas.filter(col(c).isNull()).count())
# Escribe en un comentario qué problemas ves: 
#La columna canal tiene muhos tipso debido al uso de minusculas/mayusculas y espacios a la hora de escribirlo.
# Hay 9 precios nulos, es decir, que hay fallo porque hay 9 entardas sin precio



# PARTE 2 · Limpieza (1,5 puntos)
#2.1 Deja la columna canal con solo tres valores (web, app y taquilla)
# y cuenta las ventas de cada canal. 
ventas = ventas.withColumn("canal", trim(lower("canal")))
ventas.groupBy("canal").count().show()
#app: 295, web: 60, taquilla:459

#2.2 Muestra las ventas con 0 entradas (son ventas anuladas) y elimínalas. ¿Cuántas ventas quedan?
print(ventas.select("num_entradas").count()) #1355
ventas = ventas.filter(col("num_entradas") != 0)
print(ventas.select("num_entradas").count())#1352

#2.3 Rellena los nulos: descuento con el texto “ninguno” 
# y precio_unitario con el precio medio redondeado a 2 decimales. 

precio_medio = round(ventas.agg(F.avg("precio_unitario")).first()[0],2)
print(precio_medio)
ventas = ventas.fillna({"descuento": "ninguno",
                "precio_unitario": precio_medio})

# Cuenta las ventas de cada tipo de descuento y comprueba que no quedan precios nulos.
ventas.groupBy("descuento").count().show()
#jubilado: 133, :ninguno: 962, estudiante: 25

#2.4 En sesiones, la fecha se ha leído como texto: conviértela en fecha. 
sesiones = sesiones.withColumn("fecha", to_date(col("fecha")))
# Añade también la columna hora_num con la hora como número entero 
# (los dos primeros caracteres de hora). 
sesiones = sesiones.withColumn("hora_num", substring(col("hora"), 1, 2).cast("int"))

# Muestra el esquema y 3 sesiones.
sesiones.printSchema()
sesiones.show(3)

#PARTE 3 · Columnas nuevas
#3.1 Añade a ventas la columna importe:
#  número de entradas × precio unitario, 
# con un 20 % de descuento para estudiantes y un 30 % para jubilados, 
# redondeado a 2 decimales.
ventas = ventas.withColumn("importe", 
                           when(col("descuento")=="estudiante", F.round(col("num_entradas")*col("precio_unitario")*0.8, 2))
                           .when(col("descuento")=="jubilado", F.round(col("num_entradas")*col("precio_unitario")*0.7,2))
                           .otherwise(F.round(col("num_entradas")*col("precio_unitario"),2))
                           ) 
 
#  Muestra 5 ventas y calcula el total recaudado. 
ventas.show(5)
print(ventas.agg(F.sum(col("importe"))).first()[0])

# Calcula también el total recaudado (sin usar la columna importe) y comprueba que coincide.
sin_importe = (
    when(col("descuento") == "estudiante", col("num_entradas") * col("precio_unitario") * 0.8)
    .when(col("descuento") == "jubilado", col("num_entradas") * col("precio_unitario") * 0.7)
    .otherwise(col("num_entradas") * col("precio_unitario"))
)
print(ventas.agg(F.sum(sin_importe)).first()[0])

#3.2 Añade a peliculas la columna ficha, con el título en mayúsculas, un guion y el director (por ejemplo, MAR DE FONDO - Andrés Calvo), 
peliculas = peliculas.withColumn("ficha", concat(upper(col("titulo")), lit("-"), col("director"))) 
#y la columna larga, que valga true si la película dura 120 minutos o más. 
peliculas = peliculas.withColumn("larga", 
                                 when(col("duracion_min")>=120, True)
                                 .otherwise(False)) 

# Muestra la ficha, la duración y larga de todas las películas.
peliculas.select("ficha", "duracion_min", "larga").show()

#3.3 Añade a sesiones la columna dia_semana 
sesiones = sesiones.withColumn("dia_semana", dayofweek("fecha"))

# y cuenta cuántas sesiones hay en cada sala, de más a menos.
sesiones.groupBy("sala").count().show()

#(hecho con IA porque no sabia)
sesiones.groupBy("sala").agg(F.count("*").alias("num_sesiones")).orderBy(F.col("num_sesiones").desc()).show()

#PARTE 4 · Combinar DataFrames
#4.1 Crea completo añadiendo a cada venta los datos de su sesión 
completo = ventas.join
completo = ventas.join(sesiones, on="id_sesion",how="left")
completo.show(4)
# y, a continuación, los de su película, conservando todas las ventas. 
completo = completo.join(peliculas, on="id_pelicula",how="left")
completo.show(4)
# ¿Cuántas ventas son de una película que no está en el catálogo? 
# ¿Cuál es su id_pelicula? P99
sin_catalogo = completo.filter(F.col("titulo").isNull())
sin_catalogo.groupBy("id_pelicula").count().show()

#4.2 Añade a completo la columna antelacion:
#los días que pasaron entre la compra y la sesión. 
completo = completo.withColumn("antelacion", datediff(col("fecha"), col("fecha_compra")))

# ¿Cuántas ventas se hicieron el mismo día de la sesión? 290
completo.groupBy("antelacion").count().show()
# Calcula la antelación media de cada canal, redondeada a 1 decimal.
completo.groupBy("canal").agg(F.round(F.avg("antelacion"), 1)).show()

#4.3 ¿Qué películas del catálogo no tienen ninguna sesión? 
sin_sesion = completo.filter(F.col("id_sesion").isNull())
sin_sesion.groupBy("id_pelicula").count().show()
#4.4 ¿Qué sesión no ha vendido ninguna entrada? 
sin_entrada = completo.filter(F.col("num_entradas").isNull())
sin_sesion.groupBy("id_sesion").count().show()


