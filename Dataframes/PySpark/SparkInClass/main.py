# %% [markdown]
# # Práctica 1 (guiada) · Préstamos de la biblioteca universitaria
# Alumno/a:  María Bonafonte Sánchez
# Lee el enunciado completo antes de empezar. Cada apartado debe imprimir su resultado
# (show, print...) para que se pueda corregir ejecutando el fichero.

# %% [markdown]
# ## PARTE 1 · Sesión, carga y exploración 
# %% 1.1 Crear la SparkSession  · diapositiva 10
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType,IntegerType, DoubleType, DateType
from pyspark.sql.functions import col, desc, asc, trim, lower, datediff, month, when

spark = (SparkSession.builder
    .appName("EjemploClase") # nombre de la aplicación
    .master("local[*]") # en local, usando todos los núcleos
    .getOrCreate()) # crea (o reutiliza) la sesión
spark.sparkContext.setLogLevel("ERROR") # solo mostrar errores, no avisos

print(spark.version)

# %% 1.2 Leer los ficheros · diapositivas 13, 14 y 15
esquema = StructType([
    StructField("id_prestamo", StringType()),
    StructField("id_socio", StringType()),
    StructField("id_libro", StringType()),
    StructField("fecha_prestamo", DateType()),
    StructField("fecha_devolucion", DateType()),
    StructField("dias_permitidos", IntegerType()),
    StructField("valoracion", IntegerType()),
])
prestamos = spark.read.option("header", "true").schema(esquema).csv("datos/prestamos.csv")
prestamos.printSchema()

libros = spark.read.csv("datos/libros.csv", header=True, inferSchema=True)
libros.printSchema()

socios = spark.read.json("datos/socios.json")
socios.printSchema()

# %% 1.3 Explorar  · diapositivas 18 y 19
# Problemas:
# - Muestra los 5 primeros préstamos, el número de filas de cada DataFrame y las columnas de prestamos. 
prestamos.show(5)
print("prestamos:", prestamos.count(), "libros:", libros.count(), "socios:", socios.count()) #prestamos: 220 libros: 20 socios: 40
print(prestamos.columns) #['id_prestamo', 'id_socio', 'id_libro', 'fecha_prestamo', 'fecha_devolucion', 'dias_permitidos', 'valoracion']

# - Calcula las estadísticas de dias_permitidos y valoracion y las de anio_publicacion y paginas. 
prestamos.describe("dias_permitidos", "valoracion").show()
libros.describe("anio_publicacion", "paginas").show()

# - Muestra los valores distintos de centro en socios. 
socios.select("centro").distinct().show()

# - Escribe en un comentario qué problemas ves en los datos. 
#Salen muchos tipos de centro diferentesen soio por el uso de mayusculas/minusculas y espacios.  


# %% [markdown]
# ## PARTE 2 · Selección y filtrado con la API y con SQL 


#2.1 Registra los tres DataFrames como vistas temporales llamadas prestamos, libros y socios. 
# Método: createOrReplaceTempView
prestamos.createOrReplaceTempView("prestamos")
libros.createOrReplaceTempView("libros")
socios.createOrReplaceTempView("socios")

# %% 2.2 Título, autor y género de los libros  · diapositivas 23 y 27

libro_caracteristicas = libros.select("titulo", "autor", "genero")
libro_caracteristicas.show()

libro_carac_sq = spark.sql("""
    SELECT titulo, autor, genero
    FROM libros
""").show(truncate=False)

# %% 2.3 Préstamos de 7 días con valoración de 4 o más  · diapositivas 29 y 30

#2.3 ¿Cuántos préstamos de 7 días tienen una valoración de 4 o más?  #24
print(prestamos.filter((col("valoracion")>=4) &
                                   (col("dias_permitidos")==7)).\
                                    count())

print(spark.sql("""
    SELECT valoracion, dias_permitidos
    FROM prestamos
    WHERE valoracion>=4 
    AND dias_permitidos=7
""").count())


# %% 2.4 Novelas o poesía publicadas antes de 1950, de la más antigua a la más moderna  · diapositivas 31 y 32
#2.4 Muestra el título, el género y el año de las novelas o libros de poesía publicados antes de 1950, 
# ordenados del más antiguo al más moderno. 
# Con la API y con SQL.
# Método: isin ↔ IN, orderBy ↔ ORDER BY

novela_poesia = libros.filter(((col("genero")=="Novela") | (col("genero") == "Poesía")) 
                              & (col("anio_publicacion")<1950))
novela_poesia.select("titulo", "genero", "anio_publicacion").orderBy(asc("anio_publicacion")).show()

spark.sql("""
    SELECT titulo, genero, anio_publicacion
    FROM libros
    WHERE (genero = 'Novela' 
    OR genero = 'Poesía' )
    AND anio_publicacion<1950
    ORDER BY anio_publicacion ASC
""").show(truncate=False)


# %% 2.5 Los 3 libros con más páginas  · diapositiva 32
#2.5 Muestra el título y las páginas de los 3 libros más largos. 
# Con la API y con SQL.
# Método: orderBy(desc(...)), limit ↔ ORDER BY ... DESC LIMIT

libros.select("titulo", "paginas").orderBy(desc("paginas")).show(3)

spark.sql("""
    SELECT titulo, paginas
    FROM libros
    ORDER BY paginas DESC
    LIMIT 3
""").show(truncate=False)


# %% [markdown]
# ## PARTE 3 · Columnas nuevas 

# %% 3.1 Limpiar el centro de los socios  · diapositivas 35 y 37

#3.1 Limpia la columna centro de socios: 
# quita los espacios del principio y del final y
# pásala a minúsculas. 
# Comprueba que ahora solo hay 5 centros distintos y vuelve a
# registrar la vista socios.
#  Método: withColumn, trim, lower

socios = socios.withColumn("centro", lower(trim(col("centro"))))
socios.select("centro").distinct().show()  
socios.createOrReplaceTempView("socios") 

# %% 3.2 Días que duró el préstamo y mes · diapositivas 35 y 38
#Añade a prestamos dos columnas: dias_prestamo, los días que pasaron entre el préstamo y la devolución, 
prestamos = prestamos.withColumn("dias_prestamo", datediff("fecha_devolucion", "fecha_prestamo"))
# y mes, el mes del préstamo.
prestamos = prestamos.withColumn("mes", month("fecha_prestamo"))
# Muestra las 5 primeras filas con las fechas y las columnas nuevas. 
prestamos.show(5)
# Método: withColumn, datediff, month

# %% 3.3 Estado del préstamo con when y con CASE WHEN · diapositivas 36 y 49
#3.3 Añade a prestamos la columna estado: “pendiente” si el libro no se ha devuelto,
# “con retraso” si dias_prestamo es mayor que dias_permitidos y “a tiempo” en otro
# caso. 
prestamos = prestamos.withColumn(
    "estado",
    when(col("fecha_devolucion").isNull(), "pendiente")
    .when(col("dias_prestamo") > col("dias_permitidos"), "con retraso")
    .otherwise("a tiempo"))
prestamos.groupBy("estado").count().show()               # a tiempo 146, con retraso 59, pendiente 15

prestamos.createOrReplaceTempView("prestamos")

estado_sql = spark.sql("""
    SELECT id_prestamo,
    CASE WHEN fecha_devolucion IS NULL THEN 'pendiente'
        WHEN dias_prestamo>dias_permitidos THEN 'con retraso'
        ELSE 'a tiempo '
    END AS estado_sql
    FROM prestamos
""").show(truncate=False)



# %% [markdown]
# ## PARTE 4 · Valores nulos 
#.1 Cuenta los nulos de cada columna de prestamos con un bucle for 
# y, con SQL, los nulos de valoracion y de fecha_devolucion. ¿Cuántos socios no tienen tipo?
# ¿Cuántos libros no tienen paginas? 
for c in prestamos.columns:
    print(c, prestamos.filter(col(c).isNull()).count())

    

# Método: filter(col(c).isNull()).count() ↔ COUNT(*) - COUNT(columna)

# %% 4.1 Contar nulos  · diapositiva 43


# %% 4.2 Eliminar filas con nulos  · diapositiva 44


# %% 4.3 Rellenar nulos  · diapositivas 39, 45 y 46


# %% [markdown]
# ## PARTE 5 · Combinar DataFrames 

# %% 5.1 Unir los préstamos de marzo  · diapositiva 60


# %% 5.2 Préstamos con los datos del libro y del socio · diapositivas 55, 56 y 57


# %% 5.3 Libros que nunca se han prestado entre enero y marzo  · diapositiva 58


# %% [markdown]
# ## PARTE 6 · Agregaciones 

# %% 6.1 Préstamos por género  · diapositivas 49 y 32


# %% 6.2 Resumen por tipo de socio  · diapositiva 50


# %% 6.3 Autores con al menos 15 préstamos  · diapositiva 51


# %% [markdown]
# ## PARTE 7 · De Spark a pandas 

# %% 7.1 Pasar el resumen a pandas · diapositivas 63 y 69


# %% Cerrar la sesión
# spark.stop() 