from spark_session import get_spark
from pyspark.sql import functions as F

spark = get_spark("gp2-t1-clean")
# Spark 4 turns ANSI mode on by default, which makes bad values raise errors
# instead of becoming null. We want nulls so we can count and drop them.
spark.conf.set("spark.sql.ansi.enabled", "false")

raw = spark.read.parquet("data/raw_incidents.parquet")

steps = []   # (description, row count after the step)
def log(name, df):
    n = df.count()
    steps.append((name, n))
    print(f"{name}: {n:,}")
    return df

# ---- typed columns (done once, before counting) ----
df = (raw
      .withColumn("incident_ts", F.to_timestamp("cmplnt_fr_dt"))
      .withColumn("lat", F.col("latitude").cast("double"))
      .withColumn("lon", F.col("longitude").cast("double"))
      .withColumn("precinct", F.col("addr_pct_cd").cast("int"))
      .withColumn("boro_nm", F.upper(F.trim("boro_nm")))
      .withColumn("ofns_desc", F.upper(F.trim("ofns_desc")))
      .cache())

print("rows with missing cmplnt_num:", df.filter(F.col("cmplnt_num").isNull()).count())

# ---- step 1: start ----
df = log("1. raw rows", df)

# ---- step 2: duplicates ----
df = log("2. after removing duplicate reports", df.dropDuplicates(["cmplnt_num"]))

# ---- step 3: valid date ----
df = log("3. after removing rows without a valid date",
         df.filter(F.col("incident_ts").isNotNull()))

# ---- step 4: neighbourhood (precinct) ----
df = log("4. after removing rows without a neighbourhood (precinct)",
         df.filter(F.col("precinct").isNotNull() & (F.col("precinct") > 0)))

# ---- step 5: valid coordinates ----
df = log("5. after removing rows without valid coordinates",
         df.filter(F.col("lat").isNotNull() & F.col("lon").isNotNull()
                   & (F.col("lat") != 0) & (F.col("lon") != 0)
                   & F.col("lat").between(-90, 90) & F.col("lon").between(-180, 180)))

# ---- step 6: inside New York City ----
BOROS = ["MANHATTAN", "BROOKLYN", "QUEENS", "BRONX", "STATEN ISLAND"]
df = log("6. after keeping only incidents inside NYC",
         df.filter(F.col("boro_nm").isin(BOROS)
                   & F.col("lat").between(40.45, 40.95)
                   & F.col("lon").between(-74.30, -73.65)))

# ---- final columns ----
clean = (df.withColumn("incident_date", F.to_date("incident_ts"))
           .withColumn("year", F.year("incident_ts"))
           .withColumn("month", F.month("incident_ts"))
           .select("cmplnt_num", "incident_date", "year", "month",
                   "precinct", "boro_nm", "ofns_desc", "pd_desc",
                   "law_cat_cd", "lat", "lon"))
clean.write.mode("overwrite").parquet("data/clean_incidents.parquet")

# ---- t1_summary.txt ----
stats = clean.agg(F.countDistinct("precinct").alias("n_precincts"),
                  F.min("incident_date").alias("dmin"),
                  F.max("incident_date").alias("dmax")).collect()[0]

lines = ["Task 1 summary - New York (NYPD Complaint Data Historic, qgea-i56i)", ""]
prev = None
for name, n in steps:
    removed = "" if prev is None else f"  (removed {prev - n:,})"
    lines.append(f"{name}: {n:,}{removed}")
    prev = n
lines += ["", f"Neighbourhoods (police precincts): {stats['n_precincts']}",
          f"Date range: {stats['dmin']} to {stats['dmax']}"]
open("t1_summary.txt", "w", encoding="utf-8").write("\n".join(lines))
print("\n".join(lines))

# ---- for the next step (category mapping): most common offence values ----
print("\nDistinct offence values:", clean.select("ofns_desc").distinct().count())
(clean.groupBy("ofns_desc").count().orderBy(F.desc("count"))
      .show(100, truncate=False))