#!/usr/bin/env python3
"""Validate the catalog format AND cross-record references before publication."""
import hashlib, json, math
from pathlib import Path
from datetime import datetime
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
SCHEMA = load(ROOT / "schemas/catalog-v1.schema.json")
Draft202012Validator.check_schema(SCHEMA)

def schema_check(name, data):
    schema = {"$schema": SCHEMA["$schema"], "$defs": SCHEMA["$defs"], "$ref": "#/$defs/" + name}
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(data)

def unique(seq, label):
    if len(set(seq)) != len(seq):
        raise ValueError(f"duplicate {label}")

def require(test, message):
    if not test:
        raise ValueError(message)

def check_records(records, caps, live=True):
    cats = {c["id"]: c for c in records["categories"]}
    unique([c["id"] for c in records["categories"]], "category IDs")
    for c in cats.values():
        parents = {c["id"]}
        parent = c["parentId"]
        while parent:
            require(parent in cats and parent not in parents, "missing/cyclic category parent: "+c["id"])
            parents.add(parent)
            parent = cats[parent]["parentId"]
    by = {}
    for key in records:
        if key == "categories": continue
        vals = records[key]
        pairs = [(v["id"], v["revision"]) for v in vals]
        unique(pairs, key+" id/revision")
        by[key] = dict(zip(pairs,vals))
    def resolve(group, r):
        return by[group][(r["id"], r["revision"])]
    def exists(group, id):
        return any(k[0] == id for k in by[group])
    releases = {r["tag"]:r for r in records["releases"]}
    unique(list(r["tag"] for r in records["releases"]), "release tags")
    byte_hashes = [f["sha256"] for f in records["files"]]
    unique(byte_hashes, "binary digests (use shared file reference instead)")
    for f in records["files"]:
        if live:
            require(f["releaseTag"] in releases, "missing release "+f["releaseTag"])
            require("example.invalid" not in f["url"], "demo URL in live index")
    for r in releases.values():
        fs = [f for f in records["files"] if f["releaseTag"] == r["tag"]]
        require(r["fileCount"] == len(fs) and r["bytes"] == sum(f["bytes"] for f in fs),"release counts do not match")
    for c in records["companies"]:
        if "logoFile" in c: resolve("files",c["logoFile"])
    for s in records["sources"]:
        if s.get("companyId"): require(exists("companies",s["companyId"]),"unknown source company")
    for group, kind in (("models","model"),("materials","material")):
        for a in records[group]:
            src = resolve("sources",a["source"])
            if live and a["status"] == "active":
                require(src["rights"]["redistributionAllowed"] and a["rights"]["redistributionAllowed"],"redistribution not approved")
                require(src["status"] == "active", "active asset has inactive source")
            for c in a["categoryIds"]:
                require(c in cats and kind in cats[c]["kinds"],"unknown/incompatible category "+c)
            for company in [a.get("companyId"),a.get("brandId"),*a.get("supplierIds",[])]:
                if company: require(exists("companies",company),"unknown company "+company)
            if "thumbnail" in a: resolve("files",a["thumbnail"])
            require(set(a["requiredCapabilities"]) <= caps,"unregistered capability")
            if kind == "material":
                for t in a["textures"]:
                    resolve("files",t["file"])
                    if t["semantic"]=="packed": require(bool(t.get("channels")),"packed map needs channel assignments")
                    if t["semantic"] not in ("baseColor","emissive"): require(t["colorSpace"]=="linear","data map must be linear")
                continue
            g=a["geometry"]
            for k in ("high","mid","far"):
                if k in g: require(resolve("files",g[k])["format"]==g["format"],"geometry file format mismatch")
            p=a["parts"]; slots=a["materialSlots"]
            unique([x["id"] for x in p],"parts")
            unique([x["id"] for x in slots],"slots")
            part_ids={x["id"] for x in p}; slot_ids={x["id"] for x in slots}
            for x in p:
                require(set(x["materialSlots"])<=slot_ids,"unknown part material slot")
                require(not x.get("parentId") or x["parentId"] in part_ids,"unknown parent part")
            for x in slots:
                resolve("materials",x["defaultMaterial"])
                for m in x["allowedMaterials"]: resolve("materials",m)
            def partref(x):
                require("partId" not in x or x["partId"] in part_ids,"unknown part")
            def unitvec(v):
                require(abs(math.sqrt(sum(x*x for x in v))-1)<0.001,"normal/axis/direction must be unit length")
            comp={x["type"]:x for x in a["components"]}
            require(len(comp)==len(a["components"]),"duplicate component type")
            require({k+".v1" for k in comp}<=set(a["requiredCapabilities"]),"component missing required capability")
            if "placement" in comp:
                for x in comp["placement"]["anchors"]: partref(x); unitvec(x["normal"])
            if "physics" in comp:
                for x in comp["physics"]["colliders"]:
                    partref(x)
                    if "axis" in x: unitvec(x["axis"])
                    if "file" in x: resolve("files",x["file"])
            joint_ids=set()
            if "motion" in comp:
                js=comp["motion"]["joints"];unique([x["id"] for x in js],"joint IDs")
                for x in js:
                    partref(x);unitvec(x["axis"]);joint_ids.add(x["id"])
                    require(x["min"]<=x["initial"]<=x["max"],"joint range invalid")
                    require(x["unit"]==("m" if x["kind"]=="prismatic" else "deg"),"joint units invalid")
            power_ids=set()
            if "lighting" in comp:
                light=comp["lighting"];unique([x["id"] for x in light["powerGroups"]],"power groups")
                power_ids={x["id"] for x in light["powerGroups"]}
                unique([x["id"] for x in light["lights"]],"light IDs")
                for x in light["lights"]:
                    partref(x);require(set(x["emissivePartIds"])<=part_ids,"unknown emissive part")
                    require(x["powerGroupId"] in power_ids,"unknown light power group")
                    if "direction" in x: unitvec(x["direction"])
                    if x["kind"]=="spot": require(x["innerConeDeg"]<=x["outerConeDeg"],"spot cone invalid")
                    if x["kind"]!="directional": require(x["intensityUnit"] in ("lm","cd"),"point/spot unit invalid")
                    if "iesFile" in x: resolve("files",x["iesFile"])
            if "support-surface" in comp:
                for x in comp["support-surface"]["surfaces"]: partref(x);unitvec(x["normal"])
            if "interaction" in comp:
                for x in comp["interaction"]["actions"]:
                    require(x["targetId"] in (power_ids if x["kind"] in ("toggle-power","set-brightness") else joint_ids),"interaction target missing")
    for c in records["campaigns"]:
        require(exists("companies",c["companyId"]),"campaign company missing")
        require(all(exists("models",i) or exists("materials",i) for i in c["assetIds"]),"campaign asset missing")
        require(datetime.fromisoformat(c["startAt"])<datetime.fromisoformat(c["endAt"]),"campaign duration invalid")

def main():
    index=load(ROOT/"index.json");schema_check("index",index)
    by={}
    for group,info in index["collections"].items():
        acc=[];unique([x["page"] for x in info["pages"]],group+" pages")
        for p in info["pages"]:
            path=ROOT/p["path"];raw=path.read_bytes();page=json.loads(raw);schema_check("page",page)
            require(p["path"]==f"catalogs/{group}/r{p['revision']:06d}/p{p['page']:06d}.json","invalid page route")
            require(page["kind"]==group and page["revision"]==p["revision"] and page["page"]==p["page"],"page identity mismatch")
            require(len(raw)==p["bytes"]<=index["pageMaxBytes"] and hashlib.sha256(raw).hexdigest()==p["sha256"],"page hash or length mismatch")
            require(len(page["items"])==p["count"],"page item count mismatch");acc.extend(page["items"])
        require(len(acc)==info["count"],"collection count mismatch");by[group]=acc
    caps=set(index["capabilities"])
    check_records(by,caps)
    print("Live catalog validated:",{k:len(v) for k,v in by.items()})
    demo=load(ROOT/"examples/street-light.demo.json")
    fake={**by,"sources":demo["sources"],"files":demo["files"],"materials":demo["materials"],"models":demo["models"]}
    for group,singular in (("sources","source"),("files","file"),("materials","material"),("models","model")):
        for rec in fake[group]:schema_check(singular,rec)
    check_records(fake,caps,live=False)
    # Negative test: lights may not reference nonexistent mesh parts.
    fake["models"][0]["components"][2]["lights"][0]["emissivePartIds"]=["nonexistent"]
    try:check_records(fake,caps,live=False)
    except ValueError as e: require("unknown emissive part" in str(e),"unexpected negative-test result")
    else:raise AssertionError("invalid bulb reference accepted")
    print("Demo and negative reference test passed")
if __name__=="__main__":main()
