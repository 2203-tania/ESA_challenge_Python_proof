import arcpy
import os
from arcpy.sa import *

arcpy.CheckOutExtension("Spatial")

# --- Workspace setup ---
ws = r"D:\Facultate\GIS_SEMII\Programming\exam"
data = os.path.join(ws, "data")
results = os.path.join(ws, "results")
excel = os.path.join(ws, "data_codes.xlsx")
study_area = os.path.join(data, "Romania.shp")

arcpy.env.workspace = results
arcpy.env.overwriteOutput = True

# --- Extract by mask all rasters in 'data' folder ---
for raster in os.listdir(data):
    if raster.endswith('.tif'):
        in_raster = os.path.join(data, raster)
        out_raster = os.path.join(data, raster)
        masked = ExtractByMask(in_raster, study_area)
        masked.save(out_raster)

# --- Reclassification rules (formatted line-by-line) ---
reclassify_rules = {
    "temperature": [
        [-9999, -2.0, 0],
        [-1.9, 0.0, 0.1],
        [0.1, 2.0, 1],
        [2.1, 4.0, 3],
        [4.1, 5.0, 4.5],
        [5.1, 6.0, 5.5],
        [6.1, 7.0, 6.5],
        [7.1, 8.0, 7.5],
        [8.1, 9.0, 8.0],
        [9.1, 10.0, 9.5],
        [10.1, 11.0, 10.5],
        [11.1, 12.0, 11.5],
        [12.1, 9999, 12.5]
    ],
    "precipitation": [
        [-9999, 300, 250],
        [301, 400, 350],
        [401, 450, 425],
        [451, 500, 475],
        [501, 550, 525],
        [551, 600, 575],
        [601, 700, 650],
        [701, 800, 750],
        [801, 1000, 900],
        [1001, 1200, 1100],
        [1201, 1400, 1300],
        [1401, 9999, 1500]
    ],
    "Panta": [
        [-9999, 2, 1],
        [2, 5, 3],
        [5, 10, 7],
        [10, 15, 12],
        [15, 20, 17],
        [20, 25, 22],
        [25, 35, 30],
        [35, 50, 42],
        [50, 100, 75],
        [100, 9999, 99]
    ],
    "edaphic_v": [
        [-9999, 10, 5],
        [11, 20, 15],
        [21, 50, 35],
        [51, 75, 63],
        [76, 100, 88],
        [101, 125, 113],
        [126, 150, 138],
        [151, 9999, 175]
    ],
    "Humus": [
        [-9999, 30, 15],
        [60, 120, 90],
        [120, 160, 140],
        [160, 200, 180],
        [200, 250, 225],
        [250, 300, 275],
        [300, 400, 350],
        [400, 600, 500],
        [600, 9999, 700]
    ],
    "ph_H1": [
        [0, 3.5, 1],
        [3.5, 4.3, 2],
        [4.3, 5.0, 3],
        [5.0, 5.4, 4],
        [5.4, 5.8, 5],
        [5.8, 6.4, 6],
        [6.4, 6.8, 7],
        [6.8, 7.2, 8],
        [7.2, 7.8, 9],
        [7.8, 8.4, 10],
        [8.4, 9.0, 11],
        [9.0, 9.4, 12],
        [9.4, 10.0, 13],
        [10.0, 14.0, 14]
    ],
    "Water_table": [
        [-9999, 0.5, 1],
        [0.5, 1.0, 2],
        [1.0, 2.0, 3],
        [2.0, 3.0, 4],
        [3.0, 5.0, 5],
        [5.0, 10.0, 6],
        [10.0, 9999, 7],
        [0.0, 0.0, 8]
    ]
}

# --- Reclassify function ---
def reclassify_raster(input_path, rules, output_path):
    in_raster = Raster(input_path)
    con_expr = None
    for min_val, max_val, code in rules:
        condition = (in_raster >= min_val) & (in_raster <= max_val)
    if con_expr is None:
        con_expr = Con(condition, code)
    else:
        con_expr = Con(condition, code, con_expr)


# --- Apply reclassification ---
for raster_name, rules in reclassify_rules.items():
    input_raster = os.path.join(data, f"{raster_name}.tif")
    output_raster = os.path.join(results, f"{raster_name}_reclassified.tif")
    reclassify_raster(input_raster, rules, output_raster)

# --- Copy fixed CACO3 raster ---
arcpy.CopyRaster_management(
    os.path.join(data, "caco3_reclasificat.tif"),
    os.path.join(results, "caco3_reclassified.tif")
)

# --- Suitability mapping function ---
def crop_suitability(input_raster_path, output_raster_path, excel_file, sheet_name, code_field):
    temp_table = os.path.join("in_memory", f"{sheet_name}_table")
    arcpy.ExcelToTable_conversion(excel_file, temp_table, sheet_name)

    suitability_dict = {}
    with arcpy.da.SearchCursor(temp_table, [code_field, "PS"]) as cursor:
        for code, ps in cursor:
            suitability_dict[float(code)] = float(ps)

    in_raster = Raster(input_raster_path)
    con_expr = None
    for code, ps in suitability_dict.items():
        condition = (in_raster == code)
    if con_expr is None:
        con_expr = Con(condition, ps)
    else:
        con_expr = Con(condition, ps, con_expr)

# --- Apply suitability mapping ---
for file in os.listdir(results):
    if file.endswith("_reclassified.tif"):
        base = file.replace("_reclassified.tif", "")
        input_ras = os.path.join(results, file)
        output_ras = os.path.join(results, f"{base}_PS.tif")
        sheet = f"{base}_suitability"
        field = f"{base}_code"
        crop_suitability(input_ras, output_ras, excel, sheet, field)

# --- Multiply all _PS.tif rasters ---
ps_rasters = [
    arcpy.Raster(os.path.join(results, f))
    for f in os.listdir(results)
    if f.endswith("_PS.tif")
]

result = ps_rasters[0]
for r in ps_rasters[1:]:
    result *= r
result *= 100

output_path = os.path.join(results, "PS_suitability.tif")
result.save(output_path)
print("PS_suitability done.")

# --- Extract high-suitability zones and summarize ---
threshold = 22
high = ExtractByAttributes(result, f"VALUE > {threshold}")
high_path = os.path.join(results, "high_suitability.tif")
high.save(high_path)

int_raster = Int(high)
int_path = os.path.join(results, "high_suitability_int.tif")
int_raster.save(int_path)

summary_table = os.path.join(results, "suitability_summary.dbf")
ZonalStatisticsAsTable(
    in_zone_data=int_path,
    zone_field="Value",
    in_value_raster=result,
    out_table=summary_table,
    ignore_nodata="DATA",
    statistics_type="ALL"
)

print("done")



