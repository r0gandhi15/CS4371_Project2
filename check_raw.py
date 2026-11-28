from spark_session import get_spark
from pyspark.sql import functions as F

spark = get_spark("check")
df = spark.read.parquet("data/raw_incidents.parquet")
print("rows:", df.count())
df.select(F.min("cmplnt_fr_dt"), F.max("cmplnt_fr_dt")).show(truncate=False)
df.show(5, truncate=False)