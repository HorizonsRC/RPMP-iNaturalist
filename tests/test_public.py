# Builds the public summary from made-up sightings and checks nothing individual gets through.
import ast, datetime, json, os, sys
import pandas as pd, geopandas as gpd
src = open(os.path.join(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"), "iNat_Dashboard_Export.py"), encoding="utf-8").read()
want = {"build_payload", "date_category"}
body = [n for n in ast.parse(src).body if (isinstance(n, ast.FunctionDef) and n.name in want)
        or (isinstance(n, ast.Assign) and n.targets[0].id == "SPECIES_LIST_COUNTS")]
ns = dict(pd=pd, gpd=gpd, datetime=datetime, os=os)
exec(compile(ast.Module(body, []), "export", "exec"), ns)

def rows(prog, zone):
    return pd.DataFrame([dict(id=987650 + i, programme=prog, speciesName="CBS", observed_on="2026-12-0%d" % (i + 1),
        operatingArea="SECRETAREA", place_guess="SECRETPLACE", SMU_Name="SECRETSMU", BaseSiteID="SECRETSITE",
        is_in_site="Y" if i else "N", Designation=zone, date_category="Last 30 Days") for i in range(3)])
e, x, p = rows("Eradication", "AMZ"), rows("Exclusion", "AMZ"), rows("Progressive Containment", "AMZ")
gdb = dict(all=pd.concat([e, x, p]), eradication=e, exclusion=x, progressive=p, ok=True)
out = ns["build_payload"](gdb, {"new_obs_count": 1, "warnings": []}, {}, None)
text = json.dumps(out)
checks = {
    "no sighting IDs, areas, places, units or site IDs": "SECRET" not in text and "98765" not in text,
    "no sighting dates": "2026-12-0" not in text,
    "both sighting fields are gone": "recent_observations" not in text and "most_recent" not in text,
    "totals still right": out["total_observations"] == 9 and out["new_observations"] == 1,
    "programme counts still right": all(c["count"] == 3 for c in out["categories"].values()),
    "species counts still there": out["categories"]["eradication"]["species_breakdown"] == [{"species": "CBS", "count": 3}],
    "managed site counts still right": out["categories"]["eradication"]["in_managed_site"] == 2,
}
for k, v in checks.items(): print("PASS" if v else "FAIL", "-", k)
sys.exit(0 if all(checks.values()) else 1)
