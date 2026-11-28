import glob
from spark_session import get_spark

spark = get_spark("gp2-t1-raw")

files = sorted(f for f in glob.glob("cache/incidents/*.json")
               if not f.endswith(".meta.json"))
print("page files:", len(files))

raw = spark.read.option("multiLine", "true").json(files)
print("raw rows:", raw.count())
raw.printSchema()
raw.write.mode("overwrite").parquet("data/raw_incidents.parquet")
print("saved")