import arcpy
import os
from arcpy.sa import *

arcpy.CheckOutExtension("Spatial")

data= arcpy.GetParameterAsText(0)  
study_area= arcpy.GetParameterAsText(1)  
excel= arcpy.GetParameterAsText(2)  
extra_rasters= arcpy.GetParameterAsText(3)  
reclass_txt= arcpy.GetParameterAsText(4)  
results= arcpy.GetParameterAsText(5)  
threshold= float(arcpy.GetParameterAsText(6))  
summary_table= arcpy.GetParameterAsText(7)  
crop_code = arcpy.GetParameterAsText(8)

arcpy.env.workspace = results
arcpy.env.overwriteOutput = True

# extract by mask (Romania) all rasters 
for raster in os.listdir(data):
    if raster.endswith('.tif'):
        in_raster = os.path.join(data, raster)
        out_raster = os.path.join(data, raster)
        masked = ExtractByMask(in_raster, study_area)
        masked.save(out_raster)

# dictionary for reclassification rules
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

# empty rules dictionary for extra rasters
def load_reclass_rules_from_txt(path):
    extra_rules = {}
    current = None
    with open(path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('//'):
                continue
            if line.startswith('#'):
                current = line[1:].strip()
                extra_rules[current] = []
            else:
                minv, maxv, code = map(float, line.split())
                extra_rules[current].append([minv, maxv, code])
    return extra_rules

if os.path.exists(reclass_txt):
    extra_rules = load_reclass_rules_from_txt(reclass_txt)
else:
    extra_rules = {}
    print("No extra rules .txt found")

# define raster reclassification function
def reclassify_raster(input_path, rules, output_path):
    in_raster = Raster(input_path)
    con_expr = None
    for min_val, max_val, code in rules:
        condition = (in_raster >= min_val) & (in_raster <= max_val)
        if con_expr is None:
            con_expr = Con(condition, code)
        else:
            con_expr = Con(condition, code, con_expr)
    con_expr.save(output_path)

# call reclassification def
for raster_name, rules in reclassify_rules.items():
    input_raster = os.path.join(data, f"{raster_name}.tif")
    output_raster = os.path.join(results, f"{raster_name}_reclassified.tif")
    reclassify_raster(input_raster, rules, output_raster)

for raster_file in os.listdir(data):
    if raster_file.endswith('.tif'):
        name = os.path.splitext(raster_file)[0]
        if name not in reclassify_rules and name in extra_rules:
            input_raster = os.path.join(data, raster_file)
            output_raster = os.path.join(results, f"{name}_reclassified.tif")
            reclassify_raster(input_raster, extra_rules[name], output_raster)

# copy already reclassified caco3 to the folder results
arcpy.CopyRaster_management(
    os.path.join(data, "caco3_reclasificat.tif"),
    os.path.join(results, "caco3_reclassified.tif")
)

# def suitability reclassification
def crop_suitability(input_raster_path, output_raster_path, excel_file, sheet_name, variable_code):
    temp_table = os.path.join("in_memory", f"{sheet_name}_table")
    arcpy.ExcelToTable_conversion(excel_file, temp_table, sheet_name)

    suitability_dict = {}
    with arcpy.da.SearchCursor(temp_table, [variable_code, crop_code]) as cursor:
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
    con_expr.save(output_raster_path)

# call def suitability classification
for file in os.listdir(results):
    if file.endswith("_reclassified.tif"):
        base = file.replace("_reclassified.tif", "")
        input_ras = os.path.join(results, file)
        output_ras = os.path.join(results, f"{base}_{crop_code}.tif")
        sheet = f"{base}_suitability"
        field = f"{base}_code"
        crop_suitability(input_ras, output_ras, excel, sheet, field)

# suitability multiplication
crop_code_rasters = [
    arcpy.Raster(os.path.join(results, f))
    for f in os.listdir(results)
    if f.endswith(f"_{crop_code}.tif")

]

result = crop_code_rasters[0]
for r in crop_code_rasters[1:]:
    result *= r
result *= 100

output_path = os.path.join(results, f"{crop_code}_suitability.tif")
result.save(output_path)
print(f"{crop_code}_suitability done.")

# extract high suitability areas
threshold = 22
high = ExtractByAttributes(result, f"VALUE > {threshold}")
high_path = os.path.join(results, f"high_suitability_{crop_code}.tif")
high.save(high_path)

int_raster = Int(high)
int_path = os.path.join(results, f"high_suitability_int_{crop_code}.tif")
int_raster.save(int_path)

# zonal statistics as table
summary_table = os.path.join(results, f"suitability_summary_{crop_code}.dbf")
ZonalStatisticsAsTable(
    in_zone_data=int_path,
    zone_field="Value",
    in_value_raster=result,
    out_table=summary_table,
    ignore_nodata="DATA",
    statistics_type="ALL"
)

print("done")

