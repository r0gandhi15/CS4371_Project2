from spark_session import get_spark
from pyspark.sql import functions as F, Window
from categories import PERSONS, PROPERTY

spark = get_spark("gp2-t1-summary")
spark.conf.set("spark.sql.ansi.enabled", "false")
df = spark.read.parquet("data/clean_incidents.parquet")
n_clean = df.count()

# ---------- classify ----------
cmap = spark.createDataFrame(
    [(o, "persons") for o in PERSONS] + [(o, "property") for o in PROPERTY],
    ["ofns_desc", "category"])
df = (df.join(F.broadcast(cmap), "ofns_desc", "left")
        .withColumn("category", F.coalesce("category", F.lit("other")))
        .withColumn("ofns_desc", F.coalesce("ofns_desc", F.lit("UNKNOWN")))
        .cache())

# mapping table for the report
(df.groupBy("ofns_desc", "category").count().orderBy("category", F.desc("count"))
   .toPandas().to_csv("t1_category_mapping.csv", index=False))
cat_counts = {r["category"]: r["count"] for r in df.groupBy("category").count().collect()}
print("category counts:", cat_counts)

# ---------- summary table: precinct x year x month ----------
grp = ["precinct", "year", "month"]
counts = df.groupBy(*grp).agg(
    F.count("*").alias("total"),
    F.sum((F.col("category") == "persons").cast("int")).alias("n_persons"),
    F.sum((F.col("category") == "property").cast("int")).alias("n_property"),
    F.sum((F.col("category") == "other").cast("int")).alias("n_other"))

w = Window.partitionBy(*grp).orderBy(F.desc("c"), F.asc("ofns_desc"))
top3 = (df.groupBy(*grp, "ofns_desc").agg(F.count("*").alias("c"))
          .withColumn("r", F.row_number().over(w)).filter("r <= 3")
          .groupBy(*grp)
          .agg(F.sort_array(F.collect_list(F.struct("r", "ofns_desc"))).alias("tmp"))
          .withColumn("top3_offences", F.expr("transform(tmp, x -> x.ofns_desc)"))
          .drop("tmp"))

bw = Window.partitionBy("precinct").orderBy(F.desc("c"))
boro = (df.groupBy("precinct", "boro_nm").agg(F.count("*").alias("c"))
          .withColumn("r", F.row_number().over(bw)).filter("r = 1")
          .select("precinct", F.col("boro_nm").alias("borough")))

# full grid so months with zero incidents still appear as rows (matters for averages later)
grid = (df.select("precinct").distinct()
          .crossJoin(spark.createDataFrame([(y,) for y in (2022, 2023, 2024)], ["year"]))
          .crossJoin(spark.createDataFrame([(m,) for m in range(1, 13)], ["month"])))

out = (grid.join(counts, grp, "left").join(top3, grp, "left").join(boro, "precinct", "left")
       .fillna(0, subset=["total", "n_persons", "n_property", "n_other"])
       .withColumn("top3_offences",
                   F.coalesce("top3_offences", F.array().cast("array<string>")))
       .withColumn("neighbourhood", F.concat(F.lit("Precinct "), F.col("precinct").cast("string")))
       .select("neighbourhood", "precinct", "borough", "year", "month",
               "total", "n_persons", "n_property", "n_other", "top3_offences")
       .orderBy("precinct", "year", "month")
       .cache())

out.coalesce(1).write.mode("overwrite").parquet("neighbourhood_month.parquet")

# ---------- checks ----------
n_rows = out.count()
n_prec = out.select("precinct").distinct().count()
total_sum = out.agg(F.sum("total")).collect()[0][0]
print(f"summary rows: {n_rows} (= {n_prec} precincts x 36 months)")
print(f"sum of totals: {total_sum:,} vs clean rows: {n_clean:,}  ->",
      "OK" if total_sum == n_clean else "MISMATCH")
print("precincts with the fewest incidents (check for odd codes):")
(out.groupBy("precinct", "borough").agg(F.sum("total").alias("all_incidents"))
    .orderBy("all_incidents").show(6, truncate=False))
out.filter((F.col("precinct") == 14) & (F.col("year") == 2024) & (F.col("month") == 7)).show(truncate=False)

# ---------- append to t1_summary.txt (replace an older appendix if re-run) ----------
text = open("t1_summary.txt", encoding="utf-8").read().split("\n\nCategory counts")[0]
text += ("\n\nCategory counts (clean rows): "
         + ", ".join(f"{k}={v:,}" for k, v in sorted(cat_counts.items()))
         + f"\nSummary table rows: {n_rows} ({n_prec} precincts x 36 months)"
         + "\nOffence-to-category mapping: see t1_category_mapping.csv and categories.py\n")
open("t1_summary.txt", "w", encoding="utf-8").write(text)
print(text)