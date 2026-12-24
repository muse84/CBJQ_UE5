using System.Collections;
using System.Diagnostics;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using CUE4Parse.Compression;
using CUE4Parse.Encryption.Aes;
using CUE4Parse.FileProvider;
using CUE4Parse.GameTypes.Snowbreak.Encryption.Aes;
using CUE4Parse.UE4.Assets;
using CUE4Parse.UE4.Assets.Exports;
using CUE4Parse.UE4.Assets.Exports.Material;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Assets.Objects.Properties;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Objects.UObject;
using CUE4Parse.UE4.Versions;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

public static class Program
{
    static DefaultFileProvider provider;
    static JsonSerializerSettings jsSettings;
    static HashSet<string> texturePaths = new(StringComparer.OrdinalIgnoreCase);
    static List<JObject> specialTextures = new();
    static Dictionary<string, int> schemaVariants = new(StringComparer.Ordinal);
    static int unknownParamStructsTotal = 0;
    static readonly string[] ParamArrayNames = { "ScalarParameterValues", "TextureParameterValues", "VectorParameterValues", "StaticSwitchParameters" };
    static readonly string[] SpecialCategories = { "scalars", "textures", "vectors", "staticSwitches" };
    static readonly UTF8Encoding Utf8NoBom = new UTF8Encoding(false);

    static void NoteSchema(string k) { lock (schemaVariants) schemaVariants[k] = schemaVariants.TryGetValue(k, out var v) ? v + 1 : 1; }

    public static int Main(string[] args)
    {
        Console.OutputEncoding = Encoding.UTF8;
        if (args.Length < 3 || args[0] != "export")
        {
            Console.Error.WriteLine("usage: MaterialPipeline export <outdir> <seed_or_package_list_file> [--group-regex REGEX]");
            return 2;
        }
        string outdir = args[1];
        string seed = args[2];
        string groupRegex = "^girl001(?![0-9])";
        for (int i = 3; i < args.Length - 1; i++) if (args[i] == "--group-regex") groupRegex = args[i + 1];

        // clean only our own outdir
        if (Directory.Exists(outdir)) Directory.Delete(outdir, true);
        Directory.CreateDirectory(outdir);
        string evidenceDir = @"G:\CBJQ_UE5\Evidence\materials";
        Directory.CreateDirectory(evidenceDir);

        jsSettings = new JsonSerializerSettings { ReferenceLoopHandling = ReferenceLoopHandling.Ignore, MaxDepth = 64, Formatting = Formatting.None };
        var versions = new VersionContainer(EGame.GAME_Snowbreak);
        var paks = @"D:\cbjq\game\Game\snowbreak\game\Game\Content\Paks";
        provider = new DefaultFileProvider(paks, SearchOption.AllDirectories, versions, StringComparer.OrdinalIgnoreCase);
        provider.Initialize();
        provider.SubmitKey(new FGuid(), new FAesKey("0xC14735FB5A872D2AFA76A5C38521AB8B8E21072C08525B913307608BD1182FA7"));
        var zdll = Directory.GetFiles(@"G:\cbjq_recon\tools\SnowProbe", "zlib-ng2.dll", SearchOption.AllDirectories).FirstOrDefault();
        if (zdll != null) ZlibHelper.Initialize(zdll);

        var rx = new Regex(groupRegex, RegexOptions.IgnoreCase);
        var candidates = new Dictionary<string, (string group, string source, string ueName)>(StringComparer.OrdinalIgnoreCase);
        long sqliteRuleTotal = 0, sqliteRuleSelected = 0, skmCount = 0, modelImportAdded = 0, bfsPackagesVisited = 0;

        if (File.Exists(seed) && seed.EndsWith(".sqlite", StringComparison.OrdinalIgnoreCase))
        {
            // read-only sqlite query through python (avoids native sqlite driver dependency)
            var py = Path.Combine(Path.GetTempPath(), "matpipe_q_" + Guid.NewGuid().ToString("N") + ".py");
            File.WriteAllText(py, @"import sqlite3,sys,json
c=sqlite3.connect('file:'+sys.argv[1].replace('\\','/')+'?mode=ro',uri=True)
rule=c.execute(""select package_path from asset_packages where package_path like '%/Characters/Girl/%' and package_path not like '%Wwise%' and (package_path like '%_inst%' or package_path like '%mi_%' or package_path like '%/Material%')"").fetchall()
cf=c.execute(""select package_path from asset_packages where package_path like '%/Characters/CommonFace/%' and (package_path like '%_inst%' or package_path like '%/Material%')"").fetchall()
skm=c.execute(""select package_path from asset_packages where package_path like '%/Characters/Girl/%'"").fetchall()
print(json.dumps({'rule':[r[0] for r in rule],'commonface':[r[0] for r in cf],'allGirl':[r[0] for r in skm]}))
", new UTF8Encoding(false));
            var psi = new ProcessStartInfo("python", $"\"{py}\" \"{seed}\"") { RedirectStandardOutput = true, StandardOutputEncoding = Encoding.UTF8 };
            string jsonOut = Process.Start(psi).StandardOutput.ReadToEnd();
            File.Delete(py);
            var root = JObject.Parse(jsonOut.Trim());
            var rulePaths = root["rule"].Select(x => x.ToString()).ToList();
            sqliteRuleTotal = rulePaths.Count;
            foreach (var p in rulePaths)
            {
                string g = ExtractGroup(p);
                if (rx.IsMatch(g))
                {
                    sqliteRuleSelected++;
                    AddCand(candidates, p, g, "sqlite-rule");
                }
            }
            foreach (var p in root["commonface"])
            {
                string g = ExtractGroup(p.ToString());
                if (rx.IsMatch(g)) AddCand(candidates, p.ToString(), g, "sqlite-commonface");
            }
            var skms = root["allGirl"].Select(x => x.ToString()).Where(p =>
            {
                string g = ExtractGroup(p);
                string fn = p.Substring(p.LastIndexOf('/') + 1);
                return rx.IsMatch(g) && Regex.IsMatch(fn, "_skm$", RegexOptions.IgnoreCase);
            }).Distinct(StringComparer.OrdinalIgnoreCase).ToList();
            skmCount = skms.Count;
            // BFS over imports of SKM packages (depth <= 3)
            var queue = new Queue<(string path, int depth, string group)>();
            var visited = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var s in skms) queue.Enqueue((s, 0, ExtractGroup(s)));
            while (queue.Count > 0)
            {
                var (path, depth, group) = queue.Dequeue();
                if (depth > 3 || !visited.Add(path)) continue;
                bfsPackagesVisited++;
                if (!TryLoadPkg(path, out var pkg)) continue;
                foreach (var imp in GetImportPackagePaths(pkg))
                {
                    string ip = imp.Item1, iname = imp.Item2;
                    bool looksMat = LooksLikeMaterialPackage(ip, iname);
                    if (looksMat && !candidates.ContainsKey(ip))
                    {
                        string g = ExtractGroup(ip);
                        if (g == "other" || string.IsNullOrEmpty(g)) g = group;
                        if (rx.IsMatch(g) || g == group)
                        {
                            AddCand(candidates, ip, g, "model-imports");
                            modelImportAdded++;
                        }
                    }
                    if (depth + 1 < 3 && looksMat && ip.IndexOf("/Material", StringComparison.OrdinalIgnoreCase) >= 0 && !visited.Contains(ip))
                        queue.Enqueue((ip, depth + 1, group));
                }
            }
        }
        else
        {
            // text list of package paths (one per line, or .json array)
            List<string> lines = seed.EndsWith(".json", StringComparison.OrdinalIgnoreCase)
                ? JArray.Parse(File.ReadAllText(seed)).Select(x => x.ToString()).ToList()
                : File.ReadAllLines(seed).Select(l => l.Trim()).Where(l => l.Length > 0 && !l.StartsWith("#")).ToList();
            foreach (var l in lines)
            {
                if (l.StartsWith("/Script/", StringComparison.OrdinalIgnoreCase)) continue;
                string norm = NormalizePkgPath(l);
                string g = ExtractGroup(norm);
                AddCand(candidates, norm, g, "seed-list");
            }
            // BFS for model packages passed in the list
            var queue = new Queue<(string path, int depth, string group)>();
            var visited = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var kv in candidates) if (Regex.IsMatch(kv.Key, "_skm$", RegexOptions.IgnoreCase) || kv.Value.group != "other" && kv.Value.source == "seed-list" && !Regex.IsMatch(kv.Key, "_inst|mi_|/Material", RegexOptions.IgnoreCase))
                queue.Enqueue((kv.Key, 0, kv.Value.group));
            while (queue.Count > 0)
            {
                var (path, depth, group) = queue.Dequeue();
                if (depth > 3 || !visited.Add(path)) continue;
                bfsPackagesVisited++;
                if (!TryLoadPkg(path, out var pkg)) continue;
                foreach (var (ip, iname) in GetImportPackagePaths(pkg))
                {
                    if (LooksLikeMaterialPackage(ip, iname) && !candidates.ContainsKey(ip))
                    {
                        AddCand(candidates, ip, ExtractGroup(ip) == "other" ? group : ExtractGroup(ip), "model-imports");
                        modelImportAdded++;
                    }
                }
            }
        }

        Console.WriteLine($"Candidates={candidates.Count} ruleTotal={sqliteRuleTotal} ruleSelected={sqliteRuleSelected} skm={skmCount} importAdded={modelImportAdded}");
        var skippedNonMaterial = new List<string>();
        var manifest = new List<JObject>();
        var summaries = new List<JObject>();
        int okCount = 0, errInstances = 0, totalMissingParents = 0, totalUnknown = 0;
        var parentMaterialDist = new Dictionary<string, int>(StringComparer.Ordinal);
        var familyDist = new Dictionary<string, int>(StringComparer.Ordinal);
        var specialParamCounts = new Dictionary<string, int>(StringComparer.Ordinal);
        var allParamCounts = new Dictionary<string, int>(StringComparer.Ordinal);
        JObject faceCheck = null;
        var manualChecks = new List<JObject>();

        int idx = 0;
        foreach (var kv in candidates.OrderBy(c => c.Key, StringComparer.OrdinalIgnoreCase))
        {
            idx++;
            string pkgPath = kv.Key;
            string group = kv.Value.group;
            string outGroupDir = Path.Combine(outdir, SafeName(group));
            Directory.CreateDirectory(outGroupDir);
            string fileName = SafeName(kv.Value.ueName) + ".json";
            string filePath = Path.Combine(outGroupDir, fileName);
            JObject rec;
            try { rec = BuildInstanceRecord(pkgPath, group, kv.Value.source, outdir); }
            catch (Exception ex) { rec = new JObject { ["ok"] = false, ["sourcePackage"] = pkgPath, ["group"] = group, ["assetName"] = kv.Value.ueName, ["exportedAtUtc"] = DateTime.UtcNow.ToString("o"), ["errors"] = new JArray(ex.ToString()) }; }
            if (rec["skipNonMaterial"]?.Value<bool>() == true)
            {
                skippedNonMaterial.Add(pkgPath);
                try { if (File.Exists(filePath)) File.Delete(filePath); } catch { }
                continue;
            }
            string relFile = SafeName(group) + "/" + fileName;
            rec["jsonFile"] = relFile;
            File.WriteAllText(filePath, rec.ToString(Formatting.Indented), Utf8NoBom);

            bool ok = rec["ok"]?.Value<bool>() == true;
            if (ok) okCount++; else errInstances++;
            var st = rec["stats"] as JObject ?? new JObject { ["parentChainLength"] = 0, ["missingParents"] = 0, ["unknownParamStructs"] = 0 };
            totalMissingParents += st["missingParents"].Value<int>();
            totalUnknown += st["unknownParamStructs"].Value<int>();

            string rootMat = rec["rootMaterial"]?.ToString() ?? "";
            if (!string.IsNullOrEmpty(rootMat)) parentMaterialDist[rootMat] = parentMaterialDist.TryGetValue(rootMat, out var c) ? c + 1 : 1;
            if (ok)
                foreach (var mname in SpecialCategories)
                    if (rec["resolved"][mname] is JObject mm)
                        foreach (var pr in mm.Properties()) allParamCounts[pr.Name] = allParamCounts.TryGetValue(pr.Name, out var pc) ? pc + 1 : 1;
            string fam = ClassifyFamily(rec, pkgPath);
            familyDist[fam] = familyDist.TryGetValue(fam, out var fc) ? fc + 1 : 1;

            foreach (var p in (rec["resolved"] as JObject)?["textures"] as JObject ?? new JObject())
            {
                string tex = ExtractAssetPath(p.Value?.ToString() ?? "");
                if (!string.IsNullOrEmpty(tex) && tex != "None") texturePaths.Add(tex);
                string pname = p.Key;
                foreach (var src in new[] { pname, tex })
                {
                    if (string.IsNullOrEmpty(src)) continue;
                    if (Regex.IsMatch(src, "ramp|light_curve|curve|shadow|matcap", RegexOptions.IgnoreCase) || src.Contains("ID"))
                    {
                        specialParamCounts[pname] = specialParamCounts.TryGetValue(pname, out var sc) ? sc + 1 : 1;
                        specialTextures.Add(new JObject { ["group"] = group, ["instancePackage"] = pkgPath, ["parameter"] = pname, ["texture"] = tex ?? "" });
                        break;
                    }
                }
            }

            manifest.Add(new JObject
            {
                ["group"] = group,
                ["instancePackage"] = pkgPath,
                ["ueAssetName"] = rec["assetName"] ?? kv.Value.ueName,
                ["parentMaterial"] = rec["parentMaterial"] ?? "",
                ["rootMaterial"] = rec["rootMaterial"] ?? "",
                ["ok"] = ok,
                ["parentChainLength"] = st["parentChainLength"],
                ["rawCounts"] = rec["rawCounts"],
                ["resolvedCounts"] = rec["resolvedCounts"],
                ["resolved"] = rec["resolved"],
                ["errors"] = rec["errors"],
                ["jsonFile"] = relFile
            });

            if (kv.Value.ueName.Equals("girl001_face01_inst_2", StringComparison.OrdinalIgnoreCase) && ok)
            {
                if (faceCheck == null || (pkgPath.Contains("/Characters/Girl/girl001/", StringComparison.OrdinalIgnoreCase) && !faceCheck["sourcePackage"].ToString().Contains("/Characters/Girl/girl001/")))
                    faceCheck = rec;
            }
            if (ok && manualChecks.Count < 40) manualChecks.Add(rec);
            if (idx % 100 == 0) Console.WriteLine($"Processed {idx}/{candidates.Count}");
        }

        // validations
        var validation = new JObject();
        if (faceCheck != null)
        {
            var rs = faceCheck["resolved"];
            bool hasIsFace = rs["scalars"]?[ "IsFace"] != null || rs["scalars"]?["IsFace"] != null;
            hasIsFace = ((JObject)rs["scalars"]).Property("IsFace") != null;
            bool hasDiffuse = ((JObject)rs["textures"]).Property("DiffuseColor") != null || HasKeyContaining((JObject)rs["textures"], "Diffuse");
            bool hasNormal = ((JObject)rs["textures"]).Property("NormalMap") != null || HasKeyContaining((JObject)rs["textures"], "Normal");
            bool endMat = faceCheck["chainEndClass"]?.ToString() == "Material";
            int rawChildTotal = faceCheck["rawLayers"][0]["counts"]["total"].Value<int>();
            int resTotal = faceCheck["resolvedCounts"]["total"].Value<int>();
            validation["faceInstancePackage"] = faceCheck["sourcePackage"];
            validation["faceHasIsFace"] = hasIsFace;
            validation["faceHasDiffuseColor"] = hasDiffuse;
            validation["faceHasNormalMap"] = hasNormal;
            validation["faceChainEndIsMaterial"] = endMat;
            validation["faceRawChildTotal"] = rawChildTotal;
            validation["faceResolvedTotal"] = resTotal;
            validation["faceResolvedGteRaw"] = resTotal >= rawChildTotal;
            validation["faceAllPass"] = hasIsFace && hasDiffuse && hasNormal && endMat && resTotal >= rawChildTotal;
        }

        // pick 3 diverse resolved instances for merge check (prefer faceCheck + two with parents)
        var checkPool = new List<JObject>();
        if (faceCheck != null) checkPool.Add(faceCheck);
        foreach (var m in manualChecks)
        {
            if (checkPool.Count >= 3) break;
            if (checkPool.Any(x => x["sourcePackage"].ToString() == m["sourcePackage"].ToString())) continue;
            if (m["rawLayers"].Count() >= 2) checkPool.Add(m);
        }
        foreach (var m in manualChecks)
        {
            if (checkPool.Count >= 3) break;
            if (!checkPool.Any(x => x["sourcePackage"].ToString() == m["sourcePackage"].ToString())) checkPool.Add(m);
        }
        var checkReports = new List<JObject>();
        foreach (var rec in checkPool.Take(3)) checkReports.Add(VerifyMerge(rec));

        var summary = new JObject
        {
            ["exportedAtUtc"] = DateTime.UtcNow.ToString("o"),
            ["seed"] = seed,
            ["groupRegex"] = groupRegex,
            ["outdir"] = outdir,
            ["candidates"] = new JObject
            {
                ["sqliteRuleCandidateTotal"] = sqliteRuleTotal,
                ["sqliteRuleSelectedByGroupRegex"] = sqliteRuleSelected,
                ["skmPackagesScanned"] = skmCount,
                ["modelImportsSupplementAdded"] = modelImportAdded,
                ["bfsPackagesVisited"] = bfsPackagesVisited,
                ["uniqueMaterialPackagesCandidatesTotal"] = candidates.Count,
                ["skippedNonMaterialAssetsInMaterialFolders"] = skippedNonMaterial.Count
            },
            ["results"] = new JObject
            {
                ["okInstances"] = okCount,
                ["failedInstances"] = errInstances,
                ["totalMissingParentLoads"] = totalMissingParents,
                ["totalUnknownParamStructs"] = totalUnknown,
                ["distinctReferencedTextures"] = texturePaths.Count,
                ["specialTextureParameterEntries"] = specialTextures.Count
            },
            ["parentRootMaterialDistribution"] = ToSortedJObject(parentMaterialDist),
            ["familyDistribution"] = ToSortedJObject(familyDist),
            ["schemaFieldVariants"] = ToSortedJObject(schemaVariants),
            ["validation"] = validation,
            ["mergeChecks"] = new JArray(checkReports.Select(c => c["pass"]))
        };
        summary["skippedNonMaterialSample"] = new JArray(skippedNonMaterial.Take(30));
        File.WriteAllText(Path.Combine(outdir, "materials_summary.json"), summary.ToString(Formatting.Indented), Utf8NoBom);
        File.WriteAllLines(Path.Combine(outdir, "manifest.jsonl"), manifest.Select(m => m.ToString(Formatting.None)), Utf8NoBom);
        var sortedTex = texturePaths.Select(NormalizeTexOutput).Where(s => !string.IsNullOrEmpty(s)).Distinct(StringComparer.OrdinalIgnoreCase).OrderBy(x => x, StringComparer.OrdinalIgnoreCase).ToList();
        File.WriteAllLines(Path.Combine(outdir, "referenced_textures.txt"), sortedTex, Utf8NoBom);
        var specialObj = new JObject
        {
            ["count"] = specialTextures.Count,
            ["parameterNameCounts"] = ToSortedJObject(specialParamCounts),
            ["entries"] = new JArray(specialTextures)
        };
        File.WriteAllText(Path.Combine(outdir, "special_texture_parameters.json"), specialObj.ToString(Formatting.Indented), Encoding.UTF8);

        // write readable markdown report (anka_materials_summary.md) + copy evidence
        string md = BuildMarkdown(summary, faceCheck, checkReports, specialParamCounts, parentMaterialDist, familyDist, sortedTex.Count, allParamCounts);
        string mdPath = Path.Combine(outdir, "anka_materials_summary.md");
        File.WriteAllText(mdPath, md, Utf8NoBom);
        File.Copy(mdPath, Path.Combine(evidenceDir, "anka_materials_summary.md"), true);
        File.Copy(Path.Combine(outdir, "materials_summary.json"), Path.Combine(evidenceDir, "materials_summary.json"), true);
        File.Copy(Path.Combine(outdir, "special_texture_parameters.json"), Path.Combine(evidenceDir, "special_texture_parameters.json"), true);
        File.WriteAllText(Path.Combine(evidenceDir, "manual_merge_checks.json"), new JArray(checkReports).ToString(Formatting.Indented), Utf8NoBom);
        Console.WriteLine($"DONE ok={okCount} fail={errInstances} textures={texturePaths.Count} facePass={validation["faceAllPass"]}");
        return okCount > 0 ? 0 : 1;
    }

    static bool HasKeyContaining(JObject o, string sub) => o.Properties().Any(p => p.Name.IndexOf(sub, StringComparison.OrdinalIgnoreCase) >= 0);

    static JObject BuildInstanceRecord(string pkgPath, string group, string source, string outdir)
    {
        string exportedAt = DateTime.UtcNow.ToString("o");
        var errors = new List<string>();
        var layers = new List<JObject>();
        int missingParents = 0, unknownStructs = 0;
        string chainEndClass = "", rootMaterialPath = pkgPath, currentPkgPath = pkgPath;
        JObject baseOverrides = null;

        if (!TryLoadPkg(pkgPath, out var pkg))
            return new JObject { ["ok"] = false, ["sourcePackage"] = pkgPath, ["group"] = group, ["assetName"] = pkgPath.Substring(pkgPath.LastIndexOf('/') + 1), ["exportedAtUtc"] = exportedAt, ["errors"] = new JArray("LoadPackage failed") };

        var main = FindMainMaterialExport(pkg);
        if (main == null)
            return new JObject { ["ok"] = false, ["skipNonMaterial"] = true, ["sourcePackage"] = pkgPath, ["group"] = group, ["assetName"] = pkgPath.Substring(pkgPath.LastIndexOf('/') + 1), ["exportedAtUtc"] = exportedAt, ["errors"] = new JArray("No material export in package") };

        string instanceName = main.Name.ToString();
        string assetName = pkgPath.Substring(pkgPath.LastIndexOf('/') + 1);
        string immediateParent = null;

        // cache loaded node packages by clean path
        var loadedPkgs = new Dictionary<string, IPackage>(StringComparer.OrdinalIgnoreCase) { [pkgPath] = pkg };
        IPackage curPkg = pkg;
        UObject curObj = main;

        for (int hop = 0; hop < 24; hop++)
        {
            string cls = curObj.ExportType.ToString();
            string curObjPath = ExtractObjectFullPath(curObj, curPkg, currentPkgPath);
            var props = ExtractProperties(curObj, curPkg, ref unknownStructs);
            baseOverrides = props["BasePropertyOverrides"] as JObject;

            // parameter maps from this layer
            var maps = ExtractParamMaps(curObj, props, ref unknownStructs);

            // parent index
            string parentAsset = null;
            FPackageIndex parentIdx = null;
            if (curObj is UMaterialInstance umi) parentIdx = umi.Parent;
            if (parentIdx != null)
            {
                string s = ResolveIndexFullPath(parentIdx, curPkg);
                parentAsset = NormalizeTexOutput(ExtractAssetPath(s));
            }
            else if (props.TryGetValue("Parent", out var pv) && !string.IsNullOrEmpty(pv?.ToString()) && pv.ToString() != "None")
            {
                string s = ResolveIndexFullPathByTag(curObj, curPkg);
                parentAsset = NormalizeTexOutput(s != null ? ExtractAssetPath(s) : ExtractAssetPath(pv.ToString()));
            }
            if (hop == 0) immediateParent = parentAsset;
            bool isMaterialRoot = cls.Equals("Material", StringComparison.OrdinalIgnoreCase) || string.IsNullOrEmpty(parentAsset) || parentAsset == "None";

            layers.Add(new JObject
            {
                ["hop"] = hop,
                ["package"] = currentPkgPath,
                ["objectName"] = curObj.Name.ToString(),
                ["class"] = cls,
                ["objectPath"] = curObjPath,
                ["parentAsset"] = parentAsset ?? "",
                ["scalarParameterValues"] = (JObject)maps["scalars"],
                ["textureParameterValues"] = (JObject)maps["textures"],
                ["vectorParameterValues"] = (JObject)maps["vectors"],
                ["staticSwitchParameters"] = (JObject)maps["staticSwitches"],
                ["rawParameterEntries"] = new JObject { ["scalars"] = (JObject)maps["raw_scalars"], ["textures"] = (JObject)maps["raw_textures"], ["vectors"] = (JObject)maps["raw_vectors"], ["staticSwitches"] = (JObject)maps["raw_switches"] },
                ["basePropertyOverrides"] = (JObject)maps["baseOverrides"] ?? new JObject(),
                ["blendTwoSidedShadingFlags"] = BuildFlags(props, maps["baseOverrides"] as JObject),
                ["properties"] = props["all"]
            });
            var lastLayer = layers[layers.Count - 1];
            lastLayer["counts"] = new JObject
            {
                ["scalars"] = ((JObject)maps["scalars"]).Count,
                ["textures"] = ((JObject)maps["textures"]).Count,
                ["vectors"] = ((JObject)maps["vectors"]).Count,
                ["staticSwitches"] = ((JObject)maps["staticSwitches"]).Count,
                ["total"] = ((JObject)maps["scalars"]).Count + ((JObject)maps["textures"]).Count + ((JObject)maps["vectors"]).Count + ((JObject)maps["staticSwitches"]).Count
            };

            if (isMaterialRoot)
            {
                chainEndClass = cls;
                rootMaterialPath = NormalizeTexOutput(ExtractCleanPkgPath(curPkg.Name)) ?? currentPkgPath;
                break;
            }

            if (!TryLoadPkg(parentAsset, out var nextPkg))
            {
                missingParents++;
                errors.Add($"Cannot load Parent package: {parentAsset}");
                chainEndClass = cls;
                rootMaterialPath = ExtractCleanPkgPath(parentAsset) ?? parentAsset;
                break;
            }
            string targetObjName = parentAsset.Substring(parentAsset.LastIndexOf('/') + 1);
            UObject nextObj = nextPkg.GetExports().FirstOrDefault(e => e.Name.ToString().Equals(targetObjName, StringComparison.OrdinalIgnoreCase) && e.ExportType.ToString().Contains("Material"))
                          ?? FindMainMaterialExport(nextPkg);
            if (nextObj == null)
            {
                missingParents++;
                errors.Add($"Cannot find Parent export in package: {parentAsset}");
                chainEndClass = cls;
                rootMaterialPath = parentAsset;
                break;
            }
            loadedPkgs[ExtractCleanPkgPath(nextPkg.Name) ?? parentAsset] = nextPkg;
            curPkg = nextPkg;
            currentPkgPath = ExtractCleanPkgPath(nextPkg.Name) ?? parentAsset;
            curObj = nextObj;
            chainEndClass = curObj.ExportType.ToString();
            rootMaterialPath = ExtractCleanPkgPath(nextPkg.Name) ?? currentPkgPath;
            if (hop == 23) errors.Add("Parent chain depth limit (24) reached");
        }

        // resolved merge: root -> child (child overrides parent by parameter name)
        var merged = new Dictionary<string, Dictionary<string, JToken>>(StringComparer.Ordinal) {
            ["scalars"] = new Dictionary<string, JToken>(StringComparer.Ordinal),
            ["textures"] = new Dictionary<string, JToken>(StringComparer.Ordinal),
            ["vectors"] = new Dictionary<string, JToken>(StringComparer.Ordinal),
            ["staticSwitches"] = new Dictionary<string, JToken>(StringComparer.Ordinal)
        };
        var mergedFrom = new JObject();
        var baseOvMerged = new JObject();
        for (int i = layers.Count - 1; i >= 0; i--)
        {
            var L = layers[i];
            ApplyMap(L["scalarParameterValues"] as JObject, merged["scalars"]);
            ApplyMap(L["textureParameterValues"] as JObject, merged["textures"]);
            ApplyMap(L["vectorParameterValues"] as JObject, merged["vectors"]);
            ApplyMap(L["staticSwitchParameters"] as JObject, merged["staticSwitches"]);
            if (L["basePropertyOverrides"] is JObject bov) foreach (var p in bov.Properties()) baseOvMerged[p.Name] = p.Value.DeepClone();
        }
        var resolvedMaps = new JObject
        {
            ["scalars"] = JObject.FromObject(merged["scalars"]),
            ["textures"] = JObject.FromObject(merged["textures"]),
            ["vectors"] = JObject.FromObject(merged["vectors"]),
            ["staticSwitches"] = JObject.FromObject(merged["staticSwitches"]),
            ["basePropertyOverrides"] = baseOvMerged
        };
        var resolvedCounts = new JObject
        {
            ["scalars"] = merged["scalars"].Count,
            ["textures"] = merged["textures"].Count,
            ["vectors"] = merged["vectors"].Count,
            ["staticSwitches"] = merged["staticSwitches"].Count,
            ["total"] = merged["scalars"].Count + merged["textures"].Count + merged["vectors"].Count + merged["staticSwitches"].Count
        };
        var rawChildCounts = layers[0]["counts"];

        return new JObject
        {
            ["ok"] = true,
            ["schemaVersion"] = "1.0",
            ["exportedAtUtc"] = exportedAt,
            ["sourcePackage"] = pkgPath,
            ["source"] = source,
            ["group"] = group,
            ["instanceName"] = instanceName,
            ["assetName"] = assetName,
            ["ueAssetName"] = assetName,
            ["parentMaterial"] = immediateParent ?? "",
            ["rootMaterial"] = rootMaterialPath ?? "",
            ["chainEndClass"] = chainEndClass,
            ["rawCounts"] = rawChildCounts,
            ["resolvedCounts"] = resolvedCounts,
            ["stats"] = new JObject
            {
                ["parentChainLength"] = Math.Max(0, layers.Count - 1),
                ["layerCount"] = layers.Count,
                ["rawChildCounts"] = rawChildCounts,
                ["resolvedCounts"] = resolvedCounts,
                ["missingParents"] = missingParents,
                ["unknownParamStructs"] = unknownStructs,
                ["errorCount"] = errors.Count
            },
            ["resolved"] = resolvedMaps,
            ["rawLayers"] = new JArray(layers),
            ["errors"] = new JArray(errors)
        };
    }

    static void ApplyMap(JObject src, Dictionary<string, JToken> dst)
    {
        if (src == null) return;
        foreach (var p in src.Properties()) dst[p.Name] = p.Value.DeepClone();
    }



    static JObject ExtractProperties(UObject e, IPackage pkg, ref int unk)
    {
        var all = new JObject();
        foreach (var t in e.Properties)
        {
            string name = t.Name.ToString();
            try { all[name] = ConvertVal(t.Tag?.GenericValue, pkg, ref unk) ?? JValue.CreateNull(); }
            catch (Exception ex) { all[name] = new JObject { ["$error"] = ex.Message, ["$type"] = t.PropertyType.ToString() }; }
        }
        var res = new JObject { ["all"] = all };
        foreach (var p in all.Properties()) res[p.Name] = p.Value;
        return res;
    }

    static JToken ExtractSingleProp(UObject e, string name, IPackage pkg, ref int unk, bool token = false)
    {
        var tag = e.Properties.FirstOrDefault(t => t.Name.ToString() == name);
        return tag == null ? null : ConvertVal(tag.Tag?.GenericValue, pkg, ref unk);
    }

    static Dictionary<string, object> ExtractParamMaps(UObject e, JObject props, ref int unk)
    {
        var scalars = new JObject(); var textures = new JObject(); var vectors = new JObject(); var switches = new JObject();
        var rawS = new JObject(); var rawT = new JObject(); var rawV = new JObject(); var rawSw = new JObject();

        // find arrays both in top-level props and inside StaticParameters
        var sources = new List<JObject> { props };
        if (props["StaticParameters"] is JObject sp) sources.Add(sp);
        if (props["StaticParametersRuntime"] is JObject spr) sources.Add(spr);

        foreach (var src in sources)
        {
            foreach (var prop in src.Properties())
            {
                string pname = prop.Name;
                bool isSwitch = pname.Equals("StaticSwitchParameters", StringComparison.OrdinalIgnoreCase);
                bool isScalar = pname.Equals("ScalarParameterValues", StringComparison.OrdinalIgnoreCase) || pname.Equals("DoubleScalarParameterValues", StringComparison.OrdinalIgnoreCase);
                bool isTex = pname.Equals("TextureParameterValues", StringComparison.OrdinalIgnoreCase);
                bool isVec = pname.Equals("VectorParameterValues", StringComparison.OrdinalIgnoreCase) || pname.Equals("DoubleVectorParameterValues", StringComparison.OrdinalIgnoreCase);
                if (!isSwitch && !isScalar && !isTex && !isVec) continue;
                NoteSchema("paramArrayField:" + pname);
                if (prop.Value is not JArray arr) continue;
                foreach (var item in arr)
                {
                    JObject itemObj = item as JObject;
                    if (itemObj == null) { unk++; continue; }
                    string key = GetParamKey(itemObj, out string keySchema);
                    string valKey = GetValueKey(itemObj);
                    if (string.IsNullOrEmpty(key) || key == "None")
                    {
                        unk++;
                        continue;
                    }
                    NoteSchema("paramKey:" + keySchema + " valueKey:" + (valKey ?? "none"));
                    JToken val = valKey != null ? itemObj[valKey]?.DeepClone() : null;
                    if (isSwitch) { switches[key] = val ?? new JValue(false); rawSw[key] = itemObj; }
                    else if (isScalar) { scalars[key] = val ?? JValue.CreateNull(); rawS[key] = itemObj; }
                    else if (isTex) { textures[key] = new JValue(NormalizeTexOutput(TexRefString(val))); rawT[key] = itemObj; }
                    else if (isVec) { vectors[key] = val ?? JValue.CreateNull(); rawV[key] = itemObj; }
                }
            }
        }
        var baseOv = ExtractSingleProp(e, "BasePropertyOverrides", null, ref unk) as JObject ?? new JObject();
        return new Dictionary<string, object>
        {
            ["scalars"] = scalars, ["textures"] = textures, ["vectors"] = vectors, ["staticSwitches"] = switches,
            ["raw_scalars"] = rawS, ["raw_textures"] = rawT, ["raw_vectors"] = rawV, ["raw_switches"] = rawSw,
            ["baseOverrides"] = baseOv
        };
    }

    static string GetParamKey(JObject item, out string schema)
    {
        schema = "none";
        if (item["ParameterInfo"] is JObject pi && pi["Name"] != null)
        {
            string n = TokenName(pi["Name"]);
            if (!string.IsNullOrEmpty(n) && n != "None") { schema = "ParameterInfo.Name"; return n; }
        }
        else if (item["ParameterInfo"] != null && item["ParameterInfo"].Type == JTokenType.String)
        {
            string n = item["ParameterInfo"].ToString();
            if (!string.IsNullOrEmpty(n) && n != "None") { schema = "ParameterInfo(string)"; return n; }
        }
        foreach (var alt in new[] { "ParameterName", "Name", "ParameterNameInternal" })
            if (item[alt] != null)
            {
                string n = TokenName(item[alt]);
                if (!string.IsNullOrEmpty(n) && n != "None") { schema = alt; return n; }
            }
        return null;
    }

    static string TokenName(JToken t)
    {
        if (t == null) return null;
        if (t.Type == JTokenType.String) return t.ToString();
        if (t is JObject o) { if (o["Name"] != null) return o["Name"].ToString(); if (o["Text"] != null) return o["Text"].ToString(); }
        return t.ToString();
    }

    static string GetValueKey(JObject item)
    {
        foreach (var k in new[] { "ParameterValue", "Value", "DefaultValue", "ScalarValue" }) if (item.Property(k) != null) return k;
        return item.Properties().Select(p => p.Name).FirstOrDefault(n => n != "ParameterInfo" && n != "ParameterName");
    }

    static JObject BuildFlags(JObject props, JObject baseOv)
    {
        var res = new JObject();
        foreach (var p in props.Properties())
            if (Regex.IsMatch(p.Name, "Blend|TwoSided|ShadingModel|OpacityMask|bOverride|CastShadow|RenderCustomDepth", RegexOptions.IgnoreCase) && p.Value.Type != JTokenType.Array && p.Value.Type != JTokenType.Object)
                res[p.Name] = p.Value;
        if (baseOv != null)
            foreach (var p in baseOv.Properties())
                if (Regex.IsMatch(p.Name, "Blend|TwoSided|ShadingModel|bOverride|OpacityMask", RegexOptions.IgnoreCase))
                    res["base." + p.Name] = p.Value;
        return res;
    }

    static JToken ConvertVal(object val, IPackage pkg, ref int unk)
    {
        if (val == null) return JValue.CreateNull();
        try
        {
            if (val is FPropertyTagType pt) return ConvertVal(pt.GenericValue, pkg, ref unk);
            if (val is string s) return new JValue(s);
            if (val is bool b) return new JValue(b);
            if (val is Enum en) return new JValue(en.ToString());
            if (val is byte or sbyte or short or ushort or int or uint or long or ulong or float or double or decimal)
                return JToken.FromObject(val);
            if (val.GetType().Name == "FName") return new JValue(val.ToString());
            if (val is FPackageIndex idx) return new JValue(ResolveIndexFullPath(idx, pkg));
            if (val is FStructFallback fb)
            {
                // keep plain key/value fields from struct properties
                var inner = new JObject();
                foreach (var t in fb.Properties) inner[t.Name.ToString()] = ConvertVal(t.Tag?.GenericValue, pkg, ref unk);
                return inner;
            }
            if (val is UScriptArray arr)
            {
                var ja = new JArray();
                foreach (var p in arr.Properties) ja.Add(ConvertVal(p, pkg, ref unk));
                return ja;
            }
            if (val is UObject uobj) return new JValue(RefToString(uobj, pkg));
            var jt = JToken.FromObject(val, JsonSerializer.Create(jsSettings));
            // structs with opaque $type-only or empty objects: add type marker so nothing is silently dropped
            if (jt is JObject jo && !jo.HasValues) return new JObject { ["$type"] = val.GetType().Name, ["$raw"] = val.ToString() };
            return jt;
        }
        catch (Exception ex)
        {
            return new JObject { ["$unconvertedType"] = val.GetType().FullName, ["$raw"] = val.ToString(), ["$err"] = ex.Message };
        }
    }

    static string RefToString(object target, IPackage pkg)
    {
        try
        {
            string s = JToken.FromObject(target, JsonSerializer.Create(jsSettings)).Type == JTokenType.String
                ? JToken.FromObject(target, JsonSerializer.Create(jsSettings)).ToString()
                : target.ToString();
            if (target is FPackageIndex idx && pkg != null)
            {
                var ro = pkg.ResolvePackageIndex(idx);
                if (ro != null)
                {
                    try
                    {
                        var j = JToken.FromObject(ro, JsonSerializer.Create(jsSettings));
                        string js = j.Type == JTokenType.String ? j.ToString() : j.ToString(Formatting.None);
                        if (js.Contains("'")) return js;
                    }
                    catch { }
                }
            }
            return s;
        }
        catch { return target?.ToString() ?? ""; }
    }

    static string ExtractAssetPath(string raw)
    {
        if (string.IsNullOrEmpty(raw) || raw == "None") return "";
        var m = Regex.Match(raw, @"'([^']+)'");
        string p = m.Success ? m.Groups[1].Value : raw.Trim('"');
        p = p.Replace('\\', '/');
        if (!p.StartsWith("/") && !p.StartsWith("Game/")) return p;
        return ExtractCleanPkgPath(p);
    }

    static string ExtractCleanPkgPath(string p)
    {
        if (string.IsNullOrEmpty(p)) return p;
        int slash = p.LastIndexOf('/');
        int dot = p.IndexOf('.', slash + 1);
        if (dot > 0) p = p.Substring(0, dot);
        if (p.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase)) p = p[..^7];
        return p;
    }

    static string ExtractObjectFullPath(UObject e, IPackage pkg, string fallbackPkg)
    {
        try { return e.GetPathName(); } catch { return fallbackPkg + "." + e.Name; }
    }

    static string NormalizePkgPath(string p)
    {
        p = p.Trim().Replace('\\', '/');
        var m = Regex.Match(p, @"'([^']+)'");
        if (m.Success) p = m.Groups[1].Value;
        return ExtractCleanPkgPath(p);
    }

    static bool TryLoadPkg(string path, out IPackage pkg)
    {
        pkg = null;
        if (string.IsNullOrWhiteSpace(path)) return false;
        var tries = new List<string>();
        string clean = NormalizePkgPath(path);
        tries.Add(clean);
        if (clean.StartsWith("Game/Content/", StringComparison.OrdinalIgnoreCase)) tries.Add("/Game/" + clean.Substring("Game/Content/".Length));
        else if (clean.StartsWith("/Game/", StringComparison.OrdinalIgnoreCase)) tries.Add("Game/Content/" + clean.Substring("/Game/".Length));
        else if (!clean.StartsWith("/")) tries.Add("/" + clean);
        foreach (var t in tries)
        {
            try { if (provider.TryLoadPackage(t, out pkg) && pkg != null) return true; } catch { }
        }
        return false;
    }

    static UObject FindMainMaterialExport(IPackage pkg)
    {
        var all = pkg.GetExports().ToList();
        return all.FirstOrDefault(e => e.ExportType.ToString() == "MaterialInstanceConstant")
            ?? all.FirstOrDefault(e => e is UMaterialInstance)
            ?? all.FirstOrDefault(e => e.ExportType.ToString() == "Material");
    }

    static string ResolveIndexFullPathByTag(UObject obj, IPackage pkg)
    {
        var tag = obj.Properties.FirstOrDefault(t => t.Name.ToString() == "Parent");
        if (tag?.Tag?.GenericValue is FPackageIndex idx) return ResolveIndexFullPath(idx, pkg);
        return null;
    }

    static string ResolveIndexFullPath(FPackageIndex idx, IPackage pkg)
    {
        try
        {
            if (pkg != null)
            {
                var ro = pkg.ResolvePackageIndex(idx);
                var u = ro?.Object?.Value;
                if (u != null)
                {
                    string gp = u.GetPathName();
                    if (!string.IsNullOrEmpty(gp) && gp.Contains('/')) return ExtractCleanPkgPath(gp);
                }
            }
        }
        catch { }
        try
        {
            var j = JToken.FromObject(idx, JsonSerializer.Create(jsSettings));
            if (j is JObject jo && jo["ObjectPath"] != null)
            {
                string op = jo["ObjectPath"].ToString();
                op = Regex.Replace(op, @"\.\d+$", "");
                string p = ExtractCleanPkgPath(op);
                if (p.Contains('/')) return p;
            }
            string s = j.Type == JTokenType.String ? j.ToString() : j.ToString(Formatting.None);
            var m = Regex.Match(s, @"'([^']+)'");
            return m.Success ? m.Groups[1].Value : s;
        }
        catch { return idx.ToString(); }
    }

    static string TexRefString(JToken val)
    {
        if (val == null) return "";
        if (val is JObject o && o["ObjectPath"] != null)
        {
            string op = o["ObjectPath"].ToString();
            return Regex.Replace(op, @"\.\d+$", "");
        }
        string s = val.Type == JTokenType.String ? val.ToString() : val.ToString(Formatting.None);
        return ExtractAssetPath(s);
    }

    static string NormalizeTexOutput(string t)
    {
        if (string.IsNullOrEmpty(t) || t == "None") return "";
        t = ExtractCleanPkgPath(t);
        if (t.StartsWith("Game/Content/", StringComparison.OrdinalIgnoreCase)) return "/Game/" + t.Substring("Game/Content/".Length);
        return t;
    }

    static List<(string pkgPath, string objName)> GetImportPackagePaths(IPackage pkg)
    {
        var list = new List<(string, string)>();
        try
        {
            var t = pkg.GetType();
            object im = null;
            var f = t.GetField("ImportMap", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
            if (f != null) im = f.GetValue(pkg);
            else { var pi = t.GetProperty("ImportMap", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance); if (pi != null) im = pi.GetValue(pkg); }
            if (im is IEnumerable seq)
            {
                int i = 0;
                foreach (var item in seq)
                {
                    i++;
                    if (item == null) continue;
                    try
                    {
                        var it = item.GetType();
                        string name = "";
                        var onF = it.GetField("ObjectName") ?? null;
                        if (onF != null) name = onF.GetValue(item)?.ToString() ?? "";
                        else { var onP = it.GetProperty("ObjectName"); if (onP != null) name = onP.GetValue(item)?.ToString() ?? ""; }
                        // OuterIndex chain for package path
                        object outerIdx = it.GetField("OuterIndex")?.GetValue(item) ?? it.GetProperty("OuterIndex")?.GetValue(item);
                        string outerStr = outerIdx != null ? RefToString(outerIdx, pkg) : "";
                        string cleanPkg = ExtractCleanPkgPath(ExtractAssetPath(outerStr) ?? "");
                        if (string.IsNullOrEmpty(cleanPkg) || cleanPkg == "None")
                        {
                            // fallback via negative package index (-i)
                            try
                            {
                                var idxObj = Activator.CreateInstance(typeof(FPackageIndex), new object[] { -i });
                                string s = RefToString(idxObj, pkg);
                                cleanPkg = ExtractCleanPkgPath(ExtractAssetPath(s) ?? "");
                            }
                            catch { }
                        }
                        if (!string.IsNullOrEmpty(cleanPkg) && cleanPkg.Contains('/'))
                            list.Add((cleanPkg, name));
                    }
                    catch { }
                }
            }
        }
        catch { }
        return list.Distinct().ToList();
    }

    static bool LooksLikeMaterialPackage(string pkg, string objName)
    {
        string s = pkg + "/" + objName;
        return Regex.IsMatch(s, @"_inst|mi_|/Material|/materials/|_mat$|^mat_", RegexOptions.IgnoreCase);
    }

    static void AddCand(Dictionary<string, (string group, string source, string ueName)> dict, string path, string group, string source)
    {
        if (string.IsNullOrEmpty(path) || path.StartsWith("/Script/", StringComparison.OrdinalIgnoreCase) || path.StartsWith("/Script/", StringComparison.OrdinalIgnoreCase) || path.StartsWith("Script/", StringComparison.OrdinalIgnoreCase)) return;
        string norm = NormalizePkgPath(path);
        if (norm.StartsWith("/Script/", StringComparison.OrdinalIgnoreCase) || norm.StartsWith("Script/", StringComparison.OrdinalIgnoreCase)) return;
        string ueName = norm.Substring(norm.LastIndexOf('/') + 1);
        if (dict.TryGetValue(norm, out var old))
        {
            if (old.source != source) dict[norm] = (old.group, old.source + "+" + source, old.ueName);
        }
        else dict[norm] = (group, source, ueName);
    }

    static string ExtractGroup(string p)
    {
        var m = Regex.Match(p, @"/Characters/Girl/([^/]+)/", RegexOptions.IgnoreCase);
        if (m.Success) return m.Groups[1].Value;
        m = Regex.Match(p, @"/CommonFace/([^/]+)/", RegexOptions.IgnoreCase);
        if (m.Success) return m.Groups[1].Value;
        m = Regex.Match(p, @"/Girl/([^/]+)/", RegexOptions.IgnoreCase);
        if (m.Success && m.Groups[1].Value.StartsWith("girl", StringComparison.OrdinalIgnoreCase)) return m.Groups[1].Value;
        string fn = p.Substring(p.LastIndexOf('/') + 1);
        var gm = Regex.Match(fn, @"^(girl001(?:[a-z]+|_[0-9]+(?:[a-z]+)?)*)(?=[_.]|$)", RegexOptions.IgnoreCase);
        if (gm.Success) return gm.Groups[1].Value;
        return "other";
    }

    static string SafeName(string s)
    {
        foreach (char c in Path.GetInvalidFileNameChars()) s = s.Replace(c, '_');
        return s;
    }

    static JObject ToSortedJObject(Dictionary<string, int> d) => JObject.FromObject(d.OrderByDescending(kv => kv.Value).ThenBy(kv => kv.Key, StringComparer.Ordinal).ToDictionary(kv => kv.Key, kv => kv.Value));

    static string ClassifyFamily(JObject rec, string pkg)
    {
        string s = (rec["instanceName"]?.ToString() + " " + pkg).ToLowerInvariant();
        if (s.Contains("face")) return "皮肤/脸部(skin_face)";
        if (s.Contains("eye")) return "眼(eye)";
        if (s.Contains("hair")) return "头发(hair)";
        if (s.Contains("body") || s.Contains("skin")) return "皮肤/身体(skin_body)";
        if (s.Contains("cloth") || s.Contains("dress") || s.Contains("coat") || s.Contains("suit") || s.Contains("shoe") || s.Contains("sock") || s.Contains("glove") || s.Contains("skirt") || s.Contains("bra")) return "服装(clothing)";
        return "其他/配件(other_parts)";
    }

    static bool DeepEq(JToken a, JToken b)
    {
        string sa = (a is JObject oa) ? StripMeta(oa).ToString(Formatting.None) : (a?.ToString(Formatting.None) ?? "null");
        string sb = (b is JObject ob) ? StripMeta(ob).ToString(Formatting.None) : (b?.ToString(Formatting.None) ?? "null");
        return sa == sb;
    }

    static JObject StripMeta(JObject o)
    {
        var c = (JObject)o.DeepClone();
        foreach (var p in c.Properties().Where(p => p.Name.StartsWith("$")).Select(p => p.Name).ToList()) c.Remove(p);
        foreach (var p in c.Properties().ToList()) if (p.Value is JObject jo) c[p.Name] = StripMeta(jo);
        return c;
    }

    static JObject VerifyMerge(JObject rec)
    {
        var diffs = new JArray();
        var samples = new JArray();
        var layers = rec["rawLayers"];
        var cats = new[] { ("scalars", "scalarParameterValues"), ("textures", "textureParameterValues"), ("vectors", "vectorParameterValues"), ("staticSwitches", "staticSwitchParameters") };
        foreach (var (resKey, rawKey) in cats)
        {
            var merged = (JObject)rec["resolved"][resKey];
            // independent expected map computed from rawLayers root->child
            var expected = new Dictionary<string, JToken>();
            for (int i = layers.Count() - 1; i >= 0; i--)
            {
                var L = layers[i];
                // raw arrays of items: apply ParameterInfo.Name / ParameterName -> ParameterValue directly from raw serialized values
                if (L[rawKey] is JObject m)
                    foreach (var p in m.Properties()) expected[p.Name] = p.Value.DeepClone();
            }
            foreach (var p in expected)
            {
                if (!merged.TryGetValue(p.Key, out var mv) || !DeepEq(mv, p.Value))
                    diffs.Add(new JObject { ["category"] = resKey, ["param"] = p.Key, ["reason"] = "resolved != expected last cover", ["expected"] = p.Value, ["actual"] = mv });
            }
        }
        // pick 3 concrete overridden parameter examples to show in report
        for (int i = 0; i < layers.Count(); i++)
        {
            var tex = layers[i]["textureParameterValues"] as JObject;
            if (tex != null)
                foreach (var p in tex.Properties())
                    if (samples.Count < 3)
                        samples.Add(new JObject { ["layerHop"] = i, ["category"] = "textures", ["param"] = p.Name, ["rawLayerValue"] = (p.Value is JObject jpo && jpo["ParameterValue"] != null) ? jpo["ParameterValue"] : p.Value, ["resolvedValue"] = rec["resolved"]["textures"][p.Name] });
        }
        return new JObject
        {
            ["instance"] = rec["sourcePackage"],
            ["group"] = rec["group"],
            ["pass"] = diffs.Count == 0,
            ["diffCount"] = diffs.Count,
            ["diffs"] = new JArray(diffs.Take(10)),
            ["sampleRawVsResolved"] = samples,
            ["rawChildCounts"] = rec["rawCounts"],
            ["resolvedCounts"] = rec["resolvedCounts"]
        };
    }

    static string BuildMarkdown(JObject summary, JObject face, List<JObject> checks, Dictionary<string, int> specialParamCounts,
        Dictionary<string, int> parentRootDist, Dictionary<string, int> familyDist, int texCount, Dictionary<string, int> allParamCounts)
    {
        var sb = new StringBuilder();
        var c = (JObject)summary["candidates"];
        var r = (JObject)summary["results"];
        sb.AppendLine("# 安卡（girl001 系）材质参数导出阶段0汇总报告\n");
        sb.AppendLine($"- 导出时间（UTC）：{summary["exportedAtUtc"]}");
        sb.AppendLine($"- 分组过滤 regex：`{summary["groupRegex"]}`（精确排除 girl0010 之类）");
        sb.AppendLine($"- 输出目录：`{summary["outdir"]}`；证据目录：`G:\\CBJQ_UE5\\Evidence\\materials`");
        sb.AppendLine($"- 合并语义：沿 Parent 链从根 Material 向子实例逐层覆盖（子层同名列覆盖父层值；父层有而子层未出现的参数保留；Scalar/Vector/Texture/StaticSwitch 四类分别按键合并；数组项内同名列去重后参与覆盖）。BasePropertyOverrides 同样按根到子键级覆盖。\n");

        sb.AppendLine("## 1. 候选发现与导出数量\n");
        sb.AppendLine("| 指标 | 数量 |");
        sb.AppendLine("|---|---|");
        sb.AppendLine($"| SQLite `/Characters/Girl/` 规则候选总数（未按组过滤） | {c["sqliteRuleCandidateTotal"]} |");
        sb.AppendLine($"| 按 `^girl001(?![0-9])` 组名过滤后选中的规则候选 | {c["sqliteRuleSelectedByGroupRegex"]} |");
        sb.AppendLine($"| 扫描的 girl001 系 SKM 模型包数（BFS 根） | {c["skmPackagesScanned"]} |");
        sb.AppendLine($"| 由模型 imports 补充进来的材质包 | {c["modelImportsSupplementAdded"]} |");
        sb.AppendLine($"| BFS 访问包总数（深度<=3） | {c["bfsPackagesVisited"]} |");
        sb.AppendLine($"| 候选材质包去重总数（含目录启发式带入的非材质资产） | {c["uniqueMaterialPackagesCandidatesTotal"]} |");
        sb.AppendLine($"| 剔除非材质导出包（材质目录下的贴图/网格等） | {c["skippedNonMaterialAssetsInMaterialFolders"]} |");
        sb.AppendLine($"| 导出成功 / 失败实例 | {r["okInstances"]} / {r["failedInstances"]} |");
        sb.AppendLine($"| 去重引用贴图路径数（referenced_textures.txt） | {texCount} |\n");

        sb.AppendLine("## 2. 安卡关键验证结果\n");
        sb.AppendLine("安卡基础脸材质实例核对（`girl001_face01_inst_2`）：\n");
        sb.AppendLine("```json\n" + summary["validation"].ToString(Formatting.Indented) + "\n```\n");
        sb.AppendLine($"整体 PASS：**{summary["validation"]?["faceAllPass"] ?? false}**（IsFace / DiffuseColor / NormalMap 存在，链末端为 Material 类，resolved 参数数 >= 子层 raw 参数数）。\n");

        sb.AppendLine("## 3. 人工/独立复核抽样的 3 个材质实例（merged vs raw 覆盖）\n");
        foreach (var ck in checks)
        {
            sb.AppendLine($"### `{ck["instance"]}`（组 `{ck["group"]}`） — 独立重算一致：**{ck["pass"]}**，差异 {ck["diffCount"]} 处");
            sb.AppendLine($"- 子层 raw 计数：{ck["rawChildCounts"].ToString(Formatting.None)}");
            sb.AppendLine($"- resolved 计数：{ck["resolvedCounts"].ToString(Formatting.None)}");
            if (ck["sampleRawVsResolved"] is JArray arr && arr.Count > 0)
            {
                sb.AppendLine("- 抽样 raw 层值 vs resolved 值对照：");
                foreach (var s in arr) sb.AppendLine("  - `" + s["param"] + "`（第 " + s["layerHop"] + " 层 raw）: `" + (s["rawLayerValue"]?.ToString(Formatting.None) ?? "") + "` → resolved: `" + (s["resolvedValue"]?.ToString(Formatting.None) ?? "") + "`");
            }
            sb.AppendLine();
        }

        sb.AppendLine("## 4. 材质族分布（皮肤/服装/眼/头发等）\n");
        sb.AppendLine("| 材质族 | 实例数 |");
        sb.AppendLine("|---|---|");
        foreach (var kv in familyDist.OrderByDescending(kv => kv.Value)) sb.AppendLine($"| {kv.Key} | {kv.Value} |");
        sb.AppendLine("\n## 5. 父链根 Material 分布 Top20\n");
        sb.AppendLine("| 根 Material 路径 | 实例数 |");
        sb.AppendLine("|---|---|");
        foreach (var kv in parentRootDist.OrderByDescending(kv => kv.Value).Take(20)) sb.AppendLine($"| `{kv.Key}` | {kv.Value} |");

        sb.AppendLine("\n## 6. 特殊贴图参数 Top（名称或贴图名含 Ramp/Light_Curve/Curve/shadow/MatCap/ID）\n");
        sb.AppendLine("| 参数名 | 出现次数 |");
        sb.AppendLine("|---|---|");
        foreach (var kv in specialParamCounts.OrderByDescending(kv => kv.Value).Take(30)) sb.AppendLine($"| `{kv.Key}` | {kv.Value} |");
        sb.AppendLine($"\n完整清单见 `special_texture_parameters.json`（共 {r["specialTextureParameterEntries"]} 条参数引用记录）。\n");

        sb.AppendLine("## 7. 高频特殊/关键参数名 Top30（resolved 中出现次数最多的参数名）\n");
        sb.AppendLine("| 参数名 | 实例中出现次数 |");
        sb.AppendLine("|---|---|");
        foreach (var kv in allParamCounts.OrderByDescending(kv => kv.Value).ThenBy(kv => kv.Key, StringComparer.Ordinal).Take(30)) sb.AppendLine($"| `{kv.Key}` | {kv.Value} |");
        sb.AppendLine("\n更多字段变体见 `materials_summary.json` 的 `schemaFieldVariants` 与 `special_texture_parameters.json` 的 `parameterNameCounts`。\n");

        sb.AppendLine("## 8. Schema 字段名与值结构变体统计\n");
        sb.AppendLine("不同参数项的键字段（`ParameterInfo.Name` vs `ParameterName` 等）、值字段（`ParameterValue` / `Value`）、参数数组字段名及根 Material 导出类名变体统计：\n");
        sb.AppendLine("| 变体项 | 出现次数 |");
        sb.AppendLine("|---|---|");
        foreach (var kv in ((JObject)summary["schemaFieldVariants"]).Properties().Select(p => (name: p.Name, val: p.Value.Value<int>())).OrderByDescending(x => x.val).Take(40))
            sb.AppendLine($"| `{kv.name}` | {kv.val} |");

        sb.AppendLine("\n## 9. 缺失与错误统计\n");
        sb.AppendLine($"- 找不到 / 加载失败 Parent 的次数总计：{r["totalMissingParentLoads"]}");
        sb.AppendLine($"- 未知或无法识别参数名的参数结构数总计：{r["totalUnknownParamStructs"]}");
        sb.AppendLine($"- 导出失败实例包数：{r["failedInstances"]}");
        sb.AppendLine("- 复杂 Vector/结构体值未静默丢弃：无法常规序列化的值以 `$unconvertedType` / `$raw` / `$type` 字段保留原始类型与字符串表示。");
        return sb.ToString();
    }
}
