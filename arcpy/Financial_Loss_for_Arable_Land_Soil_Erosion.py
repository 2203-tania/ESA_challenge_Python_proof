# Import arcpy module
import arcpy
from arcpy import env
from arcpy.sa import *

#Enable overwriting of existing files
arcpy.env.overwriteOutput = True

# Sets workspace directory
arcpy.env.workspace = "D:/Facultate/GIS_SEMI/Programming/exam/Data_model/"
ws = "D:/Facultate/GIS_SEMI/Programming/exam/"

# Check out any necessary licenses
arcpy.CheckOutExtension("spatial")

# Variables
#stay the same throughout the script
landcover_romania_shp = ws + "Data_model/Landcover/landcover_romania.shp"
c_ro_resamp = Raster(ws + "Data_RUSLE/c_ro_resamp")
ls_ro_resamp = Raster(ws + "Data_RUSLE/ls_ro_resamp")
p_ro_resamp = Raster(ws + "Data_RUSLE/p_ro_resamp")
r_ro_resamp = Raster(ws + "Data_RUSLE/r_ro_resamp")
k_ro_resamp = Raster(ws + "Data_RUSLE/k_ro_resamp")
pret_arable_land_table_dbf = ws + "Data_model/pret_arable_land_table.dbf"

#listing the shapefiles for the different regions to be analyzed
shp = arcpy.ListFeatureClasses()

for Region in shp:
    
    if Region[0] =='S':
    
        print("Processing:", Region)

        # Process: Extract by Mask
        rusle = c_ro_resamp * ls_ro_resamp * p_ro_resamp * r_ro_resamp * k_ro_resamp
        rusle_region = ExtractByMask(rusle, Region)
        rusle_region.save(ws + "exam_model.gdb/rusle_" + Region[:-4])

        # Process: Reclassify
        rusle_reclass = Reclassify(rusle_region, "VALUE", "0 3 1;3 9 2;9 18 3;18 36 4;36 326.194366 5", "DATA")
        rusle_reclass.save(ws + "exam_model.gdb/rusle_reclass_" + Region[:-4])

        # Process: Clip landcover to region
        arable_region = ws + "exam_model.gdb/arable_region_" + Region[:-4]
        arcpy.Clip_analysis(landcover_romania_shp, Region, arable_region)

        # Process: Extract by Mask for arable region
        erosion_arable_region = ExtractByMask(rusle_reclass, arable_region)
        erosion_arable_region.save(ws + "exam_model.gdb/erosion_arable_region_" + Region[:-4])

        # Process: Convert Raster to Polygon
        er_ar_region_polyg = ws + "exam_model.gdb/er_ar_region_polyg_" + Region[:-4]
        arcpy.RasterToPolygon_conversion(erosion_arable_region, er_ar_region_polyg, "NO_SIMPLIFY")

        # Process: Spatial Join
        er_ar_region_polyg_2 = ws + "model_builder/model_builder.gdb/er_ar_region_polyg_" + Region[:-4]
        arcpy.SpatialJoin_analysis(er_ar_region_polyg, Region, er_ar_region_polyg_2)

        # Process: Join Field
        arcpy.JoinField_management(er_ar_region_polyg_2, "region", pret_arable_land_table_dbf, "region")

        # Process: Add Field
        arcpy.AddField_management(er_ar_region_polyg_2, "price_arable_ha", "DOUBLE")

        # Process: IF conditional statement to calculate financial loss
        with arcpy.da.UpdateCursor(er_ar_region_polyg_2, ["gridcode", "Shape_Area", "price_arab", "price_arable_ha"]) as cursor:
            for row in cursor:
                if row[0] >= 2:
                    row[3] = round((row[1] / 10000) * row[2], 1)  # price_arable_ha calculation
                    cursor.updateRow(row)
                else:
                    cursor.deleteRow()

        # Process: Delete unnecessary fields
        arcpy.DeleteField_management(er_ar_region_polyg_2, ["name_1", "region_1"])

        # Extract financial loss values for each county in the specific region list
        financial_loss_counties_vest = []
        table = arcpy.da.SearchCursor(er_ar_region_polyg_2, ["name", "price_arable_ha"])
        for name, price in table:
            found = False
            for i in range(len(financial_loss_counties_vest)):
                if financial_loss_counties_vest[i][0] == name:
                    financial_loss_counties_vest[i] = (financial_loss_counties_vest[i][0], financial_loss_counties_vest[i][1] + price)
                    found = True
                    break
            if not found:
                financial_loss_counties_vest.append((name, price))           
               

        print("Financial loss for", Region[:-4], ":", financial_loss_counties_vest)

print("Done")
