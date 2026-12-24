using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using CUE4Parse.Compression;
using CUE4Parse.Encryption.Aes;
using CUE4Parse.FileProvider;
using CUE4Parse.GameTypes.Snowbreak.Encryption.Aes;
using CUE4Parse.UE4.Assets;
using CUE4Parse.UE4.Assets.Exports;
using CUE4Parse.UE4.Assets.Exports.Animation;
using CUE4Parse.UE4.Assets.Exports.Engine;
using CUE4Parse.UE4.Assets.Exports.Material;
using CUE4Parse.UE4.Assets.Exports.SkeletalMesh;
using CUE4Parse.UE4.Assets.Exports.StaticMesh;
using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Objects.Core.Math;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Versions;
using CUE4Parse_Conversion.Animations;
using CUE4Parse_Conversion.Dto;
using CUE4Parse_Conversion.Formats.Meshes;
using CUE4Parse_Conversion.Options;
using CUE4Parse_Conversion.Textures;
using CUE4Parse_Conversion.Writers.ActorX.Structs.Animations;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

public static class Program
{
    static DefaultFileProvider provider;
    static ExportOptions meshOpts = new(meshFormat: EMeshFormat.Gltf2, exportMaterials: false, exportMorphTargets: true);
    static ExportOptions texOpts = new(meshFormat: EMeshFormat.Gltf2, textureFormat: ETextureFormat.Png, exportMaterials: false);
    static JsonSerializerSettings jsSettings = new() { ReferenceLoopHandling = ReferenceLoopHandling.Ignore, MaxDepth = 32, Formatting = Formatting.None };
    static Dictionary<string, Dictionary<string, string>> matPipelineTex = new(StringComparer.OrdinalIgnoreCase);
    static List<string> allFileKeys = new();

    public static int Main(string[] args)
    {
        Console.OutputEncoding = Encoding.UTF8;
        string groupsArg = "girl001", outRoot = @"G:\CBJQ_UE5\Generated\characters";
        int maxAnims = 20, maxFaceAnims = 5;
        for (int i = 0; i < args.Length - 1; i++)
        {
            switch (args[i])
            {
                case "--groups": groupsArg = args[i + 1]; break;
                case "--out": outRoot = args[i + 1]; break;
                case "--max-anims": maxAnims = int.Parse(args[i + 1]); break;
                case "--max-face-anims": maxFaceAnims = int.Parse(args[i + 1]); break;
            }
        }
        var groups = groupsArg.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries).ToList();
        Directory.CreateDirectory(outRoot);

        var versions = new VersionContainer(EGame.GAME_Snowbreak);
        var paks = @"D:\cbjq\game\Game\snowbreak\game\Game\Content\Paks";
        provider = new DefaultFileProvider(paks, SearchOption.AllDirectories, versions, StringComparer.OrdinalIgnoreCase);
        provider.Initialize();
        provider.SubmitKey(new FGuid(), new FAesKey("0xC14735FB5A872D2AFA76A5C38521AB8B8E21072C08525B913307608BD1182FA7"));
        var zdll = Directory.GetFiles(@"G:\cbjq_recon\tools\SnowProbe", "zlib-ng2.dll", SearchOption.AllDirectories).FirstOrDefault();
        if (zdll != null) ZlibHelper.Initialize(zdll);
        allFileKeys = provider.Files.Keys.ToList();
        Console.WriteLine($"Mounted files: {allFileKeys.Count}");

        // Load material pipeline resolved textures (read-only) for parent-chain inherited params.
        string matManifest = @"G:\CBJQ_UE5\Generated\materials\manifest.jsonl";
        if (File.Exists(matManifest))
        {
            foreach (var line in File.ReadLines(matManifest))
            {
                try
                {
                    var jo = JObject.Parse(line);
                    string inst = jo["instancePackage"]?.ToString();
                    if (string.IsNullOrEmpty(inst)) continue;
                    var td = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
                    if (jo["resolved"]?["textures"] is JObject texs)
                    {
                        foreach (var kv in texs)
                        {
                            string op = kv.Value?["ParameterValue"]?["ObjectPath"]?.ToString() ?? kv.Value?["ParameterValue"]?["ObjectName"]?.ToString();
                            if (!string.IsNullOrEmpty(op)) td[kv.Key] = CleanObjectPath(op);
                        }
                    }
                    matPipelineTex[NormKey(inst)] = td;
                }
                catch { }
            }
        }

        var rootManifest = new JObject
        {
            ["schema"] = "cbjq-character-export/1",
            ["generated_at_utc"] = DateTime.UtcNow.ToString("o"),
            ["tool"] = "CharacterExporter (CUE4Parse CUE4Parse-Conversion Glb Gltf2 + ConvertAnims)",
            ["paks_root"] = paks,
            ["baseline"] = "official pak baseline (DefaultFileProvider on official Paks directory; Paks/mods not separately mounted as overrides; textures/skeleton from package refs)",
            ["groups"] = new JArray()
        };
        var groupsArr = (JArray)rootManifest["groups"];
        bool allOk = true;
        foreach (var group in groups)
        {
            JObject gm = ExportGroup(group, outRoot, maxAnims, maxFaceAnims);
            groupsArr.Add(gm);
            if (!(gm["ok"]?.Value<bool>() ?? false)) allOk = false;
        }
        // Note: manifest-level per-asset ok is refreshed by scripts/verify_and_report.py with independent GLB/PIL parse.
        rootManifest["ok"] = allOk;
        rootManifest["warnings"] = new JArray(groupsArr.OfType<JObject>().SelectMany(g => g["warnings"].Children()).ToArray());
        rootManifest["unresolved"] = new JArray(groupsArr.OfType<JObject>().SelectMany(g => g["unresolved"].Children()).ToArray());
        string manifestPath = Path.Combine(outRoot, "manifest.json");
        File.WriteAllText(manifestPath, rootManifest.ToString(Formatting.Indented), new UTF8Encoding(false));
        Console.WriteLine($"Manifest written: {manifestPath} ok={allOk}");
        return 0;
    }

    static string CleanObjectPath(string p)
    {
        if (string.IsNullOrEmpty(p)) return p;
        if (p.StartsWith("Texture2D'") || p.Contains("'"))
        {
            var m = Regex.Match(p, @"'([^']+)'");
            if (m.Success) p = m.Groups[1].Value;
        }
        p = p.Replace('\\', '/');
        p = Regex.Replace(p, @"\.\d+$", "");
        return p.TrimEnd('/');
    }

    // Canonical key independent of /Game/ vs Game/Content/ prefix: e.g. characters/girl/girl001/girl001_body01_skm
    static string NormKey(string p)
    {
        p = CleanObjectPath(p ?? "").ToLowerInvariant();
        int i = p.IndexOf("game/content/", StringComparison.Ordinal);
        if (i >= 0) return p.Substring(i + "game/content/".Length);
        i = p.IndexOf("/game/", StringComparison.Ordinal);
        if (i >= 0) return p.Substring(i + "/game/".Length);
        if (p.StartsWith("game/")) return p.Substring("game/".Length);
        return p.TrimStart('/');
    }

    static string ToContentPath(string p)
    {
        // Convert normalized / provider-relative package path to Game/Content/... form for LoadPackage.
        string k = NormKey(p);
        return "Game/Content/" + k;
    }

    static bool TryLoadPkg(string path, out IPackage pkg)
    {
        pkg = null;
        if (string.IsNullOrWhiteSpace(path)) return false;
        string clean = CleanObjectPath(path);
        string k = NormKey(clean);
        string rel = Regex.Replace(clean, @"\.uasset$", "", RegexOptions.IgnoreCase);
        var tries = new List<string> { rel, ToContentPath(clean), "/Game/" + k, "Game/" + k };
        foreach (var t in tries)
        {
            try { if (provider.TryLoadPackage(t, out pkg) && pkg != null) return true; } catch { }
        }
        return false;
    }

    static IEnumerable<string> FindFilesUnder(string prefixNorm, string suffix = ".uasset")
    {
        string p = prefixNorm.ToLowerInvariant().TrimEnd('/') + "/";
        foreach (var k in allFileKeys)
        {
            string kn = NormKey(k);
            if (kn.StartsWith(p) && kn.EndsWith(suffix.ToLowerInvariant(), StringComparison.OrdinalIgnoreCase))
                yield return k;
        }
    }

    static string PkgPathOfKey(string key) => CleanObjectPath(key.Replace(".uasset", "", StringComparison.OrdinalIgnoreCase));

    static string PkgOnlyPath(string s) => CleanObjectPath(Regex.Replace(s ?? "", @"\.[^./\[\]]+$", ""));
    static string SafeObjPath(UObject o)
    {
        try { return o.GetPathName(); } catch { return o.Name?.ToString() ?? ""; }
    }

    static JObject ExportGroup(string group, string outRoot, int maxAnims, int maxFaceAnims)
    {
        string groupDir = Path.Combine(outRoot, group);
        Directory.CreateDirectory(groupDir);
        var warnings = new List<string>();
        var unresolved = new List<string>();
        var assets = new JArray();
        string gl = group.ToLowerInvariant();

        // 1. Locate body & face SKM packages from official pak file list.
        string bodySkmPath = FindSkmPackage(gl, "body", out List<string> bodyCandidates);
        string faceSkmPath = FindSkmPackage(gl, "face", out List<string> faceCandidates);
        Console.WriteLine($"[{group}] bodySkm={bodySkmPath} faceSkm={faceSkmPath}");

        USkeletalMesh bodyMesh = null, faceMesh = null;
        JObject bodyRec = null, faceRec = null;
        string bodyGlbAbs = null, faceGlbAbs = null;
        if (bodySkmPath != null && TryLoadAsset(bodySkmPath, out bodyMesh))
        {
            bodyRec = ExportSkeletalMeshAsset(group, bodyMesh, "body_mesh", Path.Combine(groupDir, "meshes"), $"{group}_body_skm.glb", warnings, out bodyGlbAbs);
            bodyRec["skeleton_is_independent_face"] = false;
            assets.Add(bodyRec);
        }
        else unresolved.Add($"body SKM package not found/loadable for {group} (candidates: {string.Join(",", bodyCandidates)})");

        if (faceSkmPath != null && TryLoadAsset(faceSkmPath, out faceMesh))
        {
            faceRec = ExportSkeletalMeshAsset(group, faceMesh, "face_mesh", Path.Combine(groupDir, "meshes"), $"{group}_face_skm.glb", warnings, out faceGlbAbs);
            faceRec["skeleton_is_independent_face"] = true;
            faceRec["skeleton_independence_note"] = "Face has its own USkeleton/SkeletalMesh; attach face mesh to head socket/bone and sync timeline on UE side (leader/follower pose or scheduled play).";
            if (bodyRec != null) faceRec["skeleton_differs_from_body"] = faceRec["skeleton_path"]?.ToString() != bodyRec["skeleton_path"]?.ToString();
            assets.Add(faceRec);
        }
        else unresolved.Add($"face SKM package not found/loadable for {group} (candidates: {string.Join(",", faceCandidates)})");

        // 2. Weapon SKM discovery (never substitute props/accessories).
        assets.Add(ExportWeapon(group, groupDir, warnings, unresolved));

        // 3. Textures from material slots + material pipeline resolved params.
        ExportTextures(group, groupDir, bodyMesh, faceMesh, assets, warnings);

        // 4. Animations: body (<=maxAnims) and face (<=maxFaceAnims).
        if (bodyMesh != null && bodyGlbAbs != null)
            ExportAnims(group, groupDir, bodyMesh, bodyGlbAbs, "anim_body", maxAnims, false, assets, warnings, unresolved);
        if (faceMesh != null && faceGlbAbs != null)
            ExportAnims(group, groupDir, faceMesh, faceGlbAbs, "anim_face", maxFaceAnims, true, assets, warnings, unresolved);
        var bodyAnimRec = assets.OfType<JObject>().FirstOrDefault(x => x["type"]?.ToString() == "anim_body");
        if (bodyAnimRec != null) {
            var cn = bodyAnimRec["clips"].Select(c => c["clip_name"]?.ToString().ToLowerInvariant()).ToList();
            if (!cn.Any(n => n.Contains("dodge") || n.Contains("roll"))) unresolved.Add("core anim dodge/roll: no package name containing dodge/roll found under character Anim folders; not fabricated.");
        }

        bool ok = true;
        foreach (var a in assets)
        {
            bool required = a["type"]?.ToString() is "body_mesh" or "face_mesh" or "texture" or "anim_body" or "anim_face";
            if (a["type"]?.ToString() == "weapon_mesh" && a["status"]?.ToString() == "missing") continue;
            if (required && !(a["ok"]?.Value<bool>() ?? false)) ok = false;
        }
        if (bodyMesh == null) ok = false;

        string sourcePkgPrefix = bodySkmPath != null ? "Game/Content/Characters/Girl/" + group + "/" : "Game/Content/Characters/Girl/";
        return new JObject
        {
            ["group"] = group,
            ["ok"] = ok,
            ["source_character_packages"] = new JObject
            {
                ["body_skm"] = bodySkmPath,
                ["face_skm"] = faceSkmPath,
                ["body_candidates"] = new JArray(bodyCandidates.ToArray()),
                ["face_candidates"] = new JArray(faceCandidates.ToArray()),
                ["source_root_prefix"] = sourcePkgPrefix
            },
            ["ue_import_notes"] = new JObject
            {
                ["recommended_format"] = "glb (glTF 2.0 binary) via unreal.AssetImportTask",
                ["body_anim_file"] = $"meshes/{group}_body_anims.glb",
                ["face_anim_file"] = $"meshes/{group}_face_anims.glb",
                ["face_attachment_and_sync"] = "Import face GLB separately to get independent face Skeleton + SKM; attach face component to body head bone and sync position/rate on UE side.",
                ["units_and_axes"] = "glTF meters, CUE4Parse SwapYZ basis (node local TRS = (x,z,y) and quat (qx,qz,qy,-qw)); UE glTF importer converts back to UE cm/Z-up (verified in girl001_clips_ue UE5.9 playback)."
            },
            ["warnings"] = new JArray(warnings.ToArray()),
            ["unresolved"] = new JArray(unresolved.ToArray()),
            ["assets"] = assets
        };
    }

    static string FindSkmPackage(string gl, string kind, out List<string> candidates)
    {
        var prefix = $"characters/girl/{gl}/";
        candidates = new List<string>();
        foreach (var f in FindFilesUnder(prefix))
        {
            string n = NormKey(f);
            string file = n.Substring(n.LastIndexOf('/') + 1).Replace(".uasset", "");
            if (!file.EndsWith("_skm")) continue;
            if (kind == "body" && file.Contains("body")) candidates.Add(PkgPathOfKey(f));
            if (kind == "face" && file.Contains("face01")) candidates.Add(PkgPathOfKey(f));
        }
        if (candidates.Count == 0)
        {
            foreach (var f in FindFilesUnder(prefix))
            {
                string file = NormKey(f);
                file = file.Substring(file.LastIndexOf('/') + 1).Replace(".uasset", "");
                if (!file.EndsWith("_skm")) continue;
                if (kind == "body" && !file.Contains("face") && file == $"{gl}_skm") candidates.Add(PkgPathOfKey(f));
                if (kind == "face" && file.Contains("face")) candidates.Add(PkgPathOfKey(f));
            }
        }
        candidates.Sort();
        // Prefer exact <group>_body01_skm (base original skin) and exact <group>_face01_skm.
        string exactBody = $"Game/Content/Characters/Girl/{gl}/{gl}_body01_skm";
        string exactFace = $"Game/Content/Characters/Girl/{gl}/{gl}_face01_skm";
        string exact = kind == "body" ? exactBody : exactFace;
        if (candidates.Any(c => NormKey(c) == NormKey(exact))) return candidates.First(c => NormKey(c) == NormKey(exact));
        return candidates.FirstOrDefault();
    }

    static bool TryLoadPkg(string path, out IPackage pkg, out UObject mainExport, Type wanted = null)
    {
        mainExport = null;
        if (!TryLoadPkg(path, out pkg)) return false;
        try
        {
            var exps = pkg.GetExports();
            mainExport = exps.FirstOrDefault(e => wanted == null || wanted.IsInstanceOfType(e)) ?? exps.FirstOrDefault();
            return mainExport != null;
        }
        catch { return false; }
    }

    static bool TryLoadAsset<T>(string pkgPath, out T obj) where T : class
    {
        obj = null;
        if (!TryLoadPkg(pkgPath, out _, out var e, typeof(T))) return false;
        obj = e as T;
        return obj != null;
    }

    static List<string> BoneNamesOf(USkinnedAsset mesh) =>
        mesh.ReferenceSkeleton.FinalRefBoneInfo.Select(b => b.Name.ToString()).ToList();

    static JObject ExportSkeletalMeshAsset(string group, USkinnedAsset mesh, string type, string dir, string fileName, List<string> warnings, out string absOut)
    {
        Directory.CreateDirectory(dir);
        absOut = Path.Combine(dir, fileName);
        var slotMap = new JArray();
        foreach (var sm in mesh.SkeletalMaterials ?? Array.Empty<FSkeletalMaterial>())
        {
            string slot = sm.ImportedMaterialSlotName?.Text ?? sm.MaterialSlotName?.Text ?? "DefaultSlot";
            string matPkg = null;
            if (sm.MaterialInterface != null && sm.MaterialInterface.TryLoad<UMaterialInterface>(out var mi))
                matPkg = PkgOnlyPath(mi.GetPathName());
            slotMap.Add(new JObject { ["slot_name"] = slot, ["material_instance_path"] = matPkg });
        }
        string skelPath = null;
        USkeleton skel = null;
        if (mesh.Skeleton != null && mesh.Skeleton.TryLoad<USkeleton>(out skel)) skelPath = PkgOnlyPath(skel.GetPathName());
        var boneNames = BoneNamesOf(mesh);
        var headBones = boneNames.Where(b => b.IndexOf("head", StringComparison.OrdinalIgnoreCase) >= 0).ToList();

        int vertCount = 0, triCount = 0, lodCount = 0;
        string rel = $"{new DirectoryInfo(dir).Parent.Name}/{new DirectoryInfo(dir).Name}/{fileName}".Replace('\\', '/');
        try
        {
            using var dto = new SkeletalMeshDto(mesh, meshOpts);
            lodCount = dto.LODs.Count;
            var gltfFormat = new GltfMeshFormat();
            var files = gltfFormat.BuildSkeletalMesh(mesh.Name, SafeObjPath(mesh), meshOpts, dto);
            var f0 = files.FirstOrDefault(f => string.IsNullOrEmpty(f.NameSuffix));
            if (f0.Data == null || f0.Data.Length == 0) f0 = files[0];
            File.WriteAllBytes(absOut, f0.Data);
            foreach (var lod in dto.LODs) { vertCount += lod.Vertices.Length; foreach (var s in lod.Sections) { triCount += s.NumFaces; } }
        }
        catch (Exception ex)
        {
            warnings.Add($"{type} {mesh.Name} GLB export failed: {ex.GetType().Name}: {ex.Message}");
            return new JObject { ["type"] = type, ["ok"] = false, ["file"] = null, ["package_path"] = CleanObjectPath(mesh.GetPathName()), ["error"] = ex.ToString() };
        }
        bool ok = File.Exists(absOut) && new FileInfo(absOut).Length > 0;
        long bytes = File.Exists(absOut) ? new FileInfo(absOut).Length : 0;
        string sha = ok ? Sha256File(absOut) : null;
        string rootBone = boneNames.Count > 0 ? boneNames[0] : null;
        return new JObject
        {
            ["type"] = type,
            ["status"] = "exported",
            ["ok"] = ok,
            ["package_path"] = CleanObjectPath(mesh.GetPathName()),
            ["file"] = ok ? RelToOut(absOut) : null,
            ["format"] = "glb",
            ["bytes"] = bytes,
            ["sha256"] = sha,
            ["skeleton_path"] = skelPath,
            ["bone_count"] = boneNames.Count,
            ["bones_sample"] = new JArray(boneNames.Take(15).ToArray()),
            ["root_bone"] = rootBone,
            ["head_bones"] = new JArray(headBones.ToArray()),
            ["material_slots"] = slotMap,
            ["lods"] = lodCount,
            ["dto_vertices_sum"] = vertCount,
            ["dto_faces_sum"] = triCount,
            ["units_in_glb"] = "meters (CUE4Parse UnitScale=0.01, SwapYZ axes; UE importer converts to cm)"
        };
    }

    static string relOutBase = null;
    static string RelToOut(string abs)
    {
        relOutBase ??= Path.GetFullPath(@"G:\CBJQ_UE5\Generated\characters") + Path.DirectorySeparatorChar;
        if (abs.StartsWith(relOutBase, StringComparison.OrdinalIgnoreCase)) return abs.Substring(relOutBase.Length).Replace('\\', '/');
        // Handle custom --out root
        return abs.Replace('\\', '/');
    }

    static JObject ExportWeapon(string group, string groupDir, List<string> warnings, List<string> unresolved)
    {
        string gl = group.ToLowerInvariant();
        // Find weapon family codes from character's anim subfolders (e.g. Anim/wp04a).
        var wpCodes = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var f in FindFilesUnder($"characters/girl/{gl}/anim"))
        {
            var parts = NormKey(f).Split('/');
            // characters/girl/<g>/anim/<wcode>/file
            if (parts.Length >= 6 && Regex.IsMatch(parts[4], @"^wp\d", RegexOptions.IgnoreCase)) wpCodes.Add(parts[4]);
        }
        var skmCandidates = new List<string>();
        var smCandidates = new List<string>();
        var weaponBps = new List<string>();
        foreach (var code in wpCodes)
        {
            foreach (var f in FindFilesUnder("characters/weapon/"))
            {
                string n = NormKey(f);
                if (!n.Contains(code.ToLowerInvariant())) continue;
                if (n.EndsWith("_skm.uasset")) skmCandidates.Add(PkgPathOfKey(f));
                else if (n.EndsWith("_sm.uasset") && !Regex.IsMatch(n, "magazine|scope|muzzle|attach|_arrow")) smCandidates.Add(PkgPathOfKey(f));
            }
            // Also look for character-specific weapon blueprints mentioning this wp code.
            foreach (var k in allFileKeys)
            {
                string n = NormKey(k);
                if (n.StartsWith("blueprints/weapons/") && n.Contains(code.ToLowerInvariant()) && n.EndsWith(".uasset") && !n.Contains("shake") && !n.Contains("light"))
                    weaponBps.Add(PkgPathOfKey(k));
            }
        }
        skmCandidates.Sort(); smCandidates.Sort(); weaponBps.Sort();

        // Check weapon blueprints' imports/props for weapon SKM packages not already listed.
        var bpSkmRefs = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var bp in weaponBps.Take(8))
        {
            try
            {
                if (!TryLoadPkg(bp, out var pkg)) continue;
                foreach (var u in pkg.GetExports())
                {
                    string js = JsonConvert.SerializeObject(u.Properties, jsSettings);
                    foreach (Match m in Regex.Matches(js, @"[A-Za-z0-9_/]+_skm"))
                    {
                        string refPath = CleanObjectPath(m.Value);
                        if (refPath.Contains("/Weapon/") || refPath.Contains("/weapon/")) bpSkmRefs.Add(refPath);
                    }
                }
            }
            catch (Exception ex) { warnings.Add($"weapon BP {bp} scan warning: {ex.Message}"); }
        }
        foreach (var s in bpSkmRefs) if (!skmCandidates.Contains(s, StringComparer.OrdinalIgnoreCase)) skmCandidates.Insert(0, s);

        if (skmCandidates.Count > 0)
        {
            foreach (var skmP in skmCandidates)
            {
                if (TryLoadAsset<USkeletalMesh>(skmP, out var wmesh))
                {
                    string fileName = $"{group}_weapon_skm.glb";
                    string abs = Path.Combine(groupDir, "meshes", fileName);
                    var rec = ExportSkeletalMeshAsset(group, wmesh, "weapon_mesh", Path.Combine(groupDir, "meshes"), fileName, warnings, out _);
                    rec["status"] = "exported";
                    rec["is_skeletal_weapon"] = true;
                    rec["is_wp04_family"] = wpCodes.Any(c => c.StartsWith("wp04", StringComparison.OrdinalIgnoreCase));
                    rec["weapon_family_codes"] = new JArray(wpCodes.ToArray());
                    rec["source"] = "Characters/Weapon *_skm and/or character weapon blueprint imports (not a character prop/accessory)";
                    rec["weapon_blueprints_checked"] = new JArray(weaponBps.Take(8).ToArray());
                    rec["ok"] = rec["ok"]?.Value<bool>() ?? false;
                    return rec;
                }
            }
        }

        // No genuine weapon SkeletalMesh -> record missing, do not pass off accessories.
        var relSm = new JArray(smCandidates.Take(12).ToArray());
        string staticRefRel = null;
        // Best-effort supplementary static weapon body GLB (clearly marked non-SKM reference, not the weapon_mesh SKM).
        if (smCandidates.Count > 0 && TryLoadAsset<UStaticMesh>(smCandidates[0], out var wsm))
        {
            try
            {
                using var sdto = new StaticMeshDto(wsm, meshOpts);
                var files = new GltfMeshFormat().BuildStaticMesh(wsm.Name, SafeObjPath(wsm), meshOpts, sdto);
                var f0 = files.First();
                string staticAbs = Path.Combine(groupDir, "meshes", $"{group}_weapon_static_ref.glb");
                File.WriteAllBytes(staticAbs, f0.Data);
                staticRefRel = $"{group}/meshes/{group}_weapon_static_ref.glb";
            }
            catch (Exception ex) { warnings.Add($"weapon static reference GLB export failed: {ex.Message}"); }
        }
        string reason = wpCodes.Count > 0
            ? $"Weapon family {string.Join(",", wpCodes)} found (character anims/weapon BPs), but no weapon SkeletalMesh (*_skm) found under Characters/Weapon for this code; base weapon parts are StaticMesh (*_sm). Character props/accessories (e.g. *_Prop*_skm) deliberately NOT used as weapon."
            : $"No weapon family code or weapon SKM resolved for {group}; character accessories not used as weapon.";
        unresolved.Add("weapon_mesh: " + reason);
        return new JObject
        {
            ["type"] = "weapon_mesh",
            ["status"] = "missing",
            ["ok"] = false,
            ["required_skeletal"] = true,
            ["package_path"] = null,
            ["file"] = null,
            ["format"] = null,
            ["weapon_family_codes"] = new JArray(wpCodes.ToArray()),
            ["is_wp04_family"] = wpCodes.Any(c => c.StartsWith("wp04", StringComparison.OrdinalIgnoreCase)),
            ["missing_reason"] = reason,
            ["candidate_weapon_static_meshes"] = relSm,
            ["static_weapon_reference_file"] = staticRefRel,
            ["static_weapon_reference_note"] = "Supplementary StaticMesh GLB (not a SkeletalMesh, does not count as weapon_mesh SKM deliverable).",
            ["weapon_blueprints_checked"] = new JArray(weaponBps.Take(8).ToArray())
        };
    }

    static void ExportTextures(string group, string groupDir, USkeletalMesh body, USkeletalMesh face, JArray assets, List<string> warnings)
    {
        string texDir = Path.Combine(groupDir, "textures");
        Directory.CreateDirectory(texDir);
        // dedup: norm package key -> export record
        var byPkg = new Dictionary<string, JObject>(StringComparer.OrdinalIgnoreCase);
        var paramUsageNotes = new List<string>();

        void CollectFromMesh(USkeletalMesh mesh, string label)
        {
            if (mesh == null) return;
            foreach (var sm in mesh.SkeletalMaterials ?? Array.Empty<FSkeletalMaterial>())
            {
                string slot = sm.ImportedMaterialSlotName?.Text ?? sm.MaterialSlotName?.Text ?? "DefaultSlot";
                if (sm.MaterialInterface == null || !sm.MaterialInterface.TryLoad<UMaterialInterface>(out var mi)) continue;
                string miPath = CleanObjectPath(mi.GetPathName());
                var found = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase); // param -> objPath or objName

                // A. Direct material instance serialized TextureParameterValues
                try
                {
                    JToken propsTok = JToken.FromObject(mi.Properties, JsonSerializer.Create(jsSettings));
                    if (propsTok is JArray parr)
                    {
                        foreach (var tag in parr)
                        {
                            string nm = tag["Name"]?.ToString();
                            if (!string.Equals(nm, "TextureParameterValues", StringComparison.OrdinalIgnoreCase)) continue;
                            if ((tag["Tag"] ?? tag["Value"]) is JArray vals)
                            {
                                foreach (var it in vals)
                                {
                                    string pn = TokName(it["ParameterInfo"]?["Name"]);
                                    string vp = CleanObjectPath(it["ParameterValue"]?["ObjectPath"]?.ToString() ?? it["ParameterValue"]?["ObjectName"]?.ToString());
                                    if (!string.IsNullOrEmpty(pn) && !string.IsNullOrEmpty(vp) && pn != "None") found[pn] = vp;
                                }
                            }
                        }
                    }
                }
                catch (Exception ex) { warnings.Add($"texture param read {miPath}: {ex.Message}"); }

                // B. Material pipeline resolved textures (parent-chain inherited)
                string nk = NormKey(miPath);
                if (matPipelineTex.TryGetValue(nk, out var resolved))
                    foreach (var kv in resolved) if (!found.ContainsKey(kv.Key)) found[kv.Key] = kv.Value;

                foreach (var kv in found)
                {
                    string pn = kv.Key;
                    ClassifyParam(pn, out string usage, out bool? srgbPref);
                    if (usage == "skip_non_pbr_aux") continue; // skip ramps/lighting curves; keep PBR & ID/skin maps
                    string texPkgPath = CleanObjectPath(kv.Value);
                    if (string.IsNullOrWhiteSpace(texPkgPath)) continue;

                    // Load texture via package path first, fallback to object search by asset name.
                    UTexture tex = null;
                    string texFullPath = null;
                    if (TryLoadAsset<UTexture>(texPkgPath, out var tLoaded)) tex = tLoaded;
                    if (tex == null)
                    {
                        string shortName = texPkgPath.Substring(texPkgPath.LastIndexOf('/') + 1).Split('.')[0];
                        var hit = allFileKeys.FirstOrDefault(k => Path.GetFileNameWithoutExtension(k).Equals(shortName, StringComparison.OrdinalIgnoreCase));
                        if (hit != null) TryLoadAsset<UTexture>(PkgPathOfKey(hit), out tex);
                    }
                    if (tex == null) { warnings.Add($"texture object could not be loaded: {pn} -> {texPkgPath} (slot {slot} on {label})"); continue; }
                    texFullPath = PkgOnlyPath(tex.GetPathName());
                    string pkgKey = NormKey(texFullPath);
                    if (byPkg.TryGetValue(pkgKey, out var existing))
                    {
                        var slotsArr = (JArray)existing["material_parameters"];
                        string tagStr = $"{label}:{slot}:{pn}";
                        if (!slotsArr.Any(x => x.ToString() == tagStr)) slotsArr.Add(tagStr);
                        continue;
                    }
                    try
                    {
                        int mip = tex.GetFirstMipIndex();
                        var decoded = tex.DecodeMip(mip, texOpts);
                        if (decoded == null) { warnings.Add($"texture decode returned null: {texFullPath}"); continue; }
                        byte[] png = decoded.Encode(texOpts, out string ext);
                        if (png == null || png.Length == 0) { warnings.Add($"texture encode returned empty: {texFullPath}"); continue; }
                        string safeName = Regex.Replace(tex.Name, @"[^A-Za-z0-9_\-]", "_") + ".png";
                        string abs = Path.Combine(texDir, safeName);
                        if (File.Exists(abs)) { abs = Path.Combine(texDir, Regex.Replace(texFullPath, @"[^A-Za-z0-9_]", "_") + ".png"); }
                        File.WriteAllBytes(abs, png);
                        string rel = $"{group}/textures/{Path.GetFileName(abs)}";
                        var rec = new JObject
                        {
                            ["type"] = "texture",
                            ["status"] = "exported",
                            ["ok"] = File.Exists(abs) && png.Length > 0,
                            ["package_path"] = texFullPath,
                            ["file"] = rel,
                            ["format"] = "png",
                            ["bytes"] = png.Length,
                            ["sha256"] = Sha256Bytes(png),
                            ["parameter_name"] = pn,
                            ["usage_classified"] = usage,
                            ["usage_classification_basis"] = "material parameter name (auxiliary texture name) + texture asset SRGB/IsNormalMap flags",
                            ["srgb"] = srgbPref ?? tex.SRGB,
                            ["asset_srgb_flag"] = tex.SRGB,
                            ["is_normal_map_flag"] = tex.IsNormalMap,
                            ["width"] = tex.PlatformData?.SizeX ?? 0,
                            ["height"] = tex.PlatformData?.SizeY ?? 0,
                            ["source_mesh"] = label,
                            ["material_parameters"] = new JArray($"{label}:{slot}:{pn}")
                        };
                        byPkg[pkgKey] = rec;
                        assets.Add(rec);
                    }
                    catch (Exception ex) { warnings.Add($"texture export failed {texFullPath}: {ex.Message}"); }
                }
            }
        }
        CollectFromMesh(body, body != null ? body.Name : "body");
        CollectFromMesh(face, face != null ? face.Name : "face");
    }

    static string TokName(JToken t)
    {
        if (t == null) return null;
        if (t.Type == JTokenType.String) return t.ToString();
        return t["Text"]?.ToString() ?? t["Name"]?.ToString();
    }

    static void ClassifyParam(string pn, out string usage, out bool? srgb)
    {
        string p = pn.ToLowerInvariant();
        srgb = null; usage = "other_material_param";
        if (p is "ramp" or "lightingcurves" or "lightcurve") { usage = "skip_non_pbr_aux"; return; }
        if (p.Contains("normal")) { usage = "normal"; srgb = false; return; }
        if (p.Contains("diffuse") || p.Contains("basecolor") || p.Contains("albedo")) { usage = "diffuse"; srgb = true; return; }
        if (p.Contains("orm")) { usage = "orm"; srgb = false; return; }
        if (p.Contains("rough") || p.Contains("metal")) { usage = "roughness_metallic"; srgb = false; return; }
        if (p.Contains("specular")) { usage = "specular_matcap"; srgb = false; return; }
        if (p.Contains("skin") || p.Contains("idmap") || p.Contains("id_")) { usage = "skin_id_mask"; srgb = false; return; }
        if (p.Contains("mask") || p.Contains("emissive") || p.Contains("ao")) { usage = p.Contains("emissive") ? "emissive" : "mask"; if (usage == "emissive") srgb = true; return; }
    }

    static void ExportAnims(string group, string groupDir, USkeletalMesh mesh, string baseGlbAbs, string type, int maxCount, bool isFace, JArray assets, List<string> warnings, List<string> unresolved)
    {
        string gl = group.ToLowerInvariant();
        USkeleton targetSkel = null;
        if (mesh.Skeleton != null) mesh.Skeleton.TryLoad<USkeleton>(out targetSkel);
        string targetSkelPath = targetSkel != null ? PkgOnlyPath(targetSkel.GetPathName()) : PkgOnlyPath(mesh.GetPathName());
        var meshBones = new HashSet<string>(BoneNamesOf(mesh), StringComparer.OrdinalIgnoreCase);

        // Candidate packages from mounted files (avoid Montage AM_/BS_/NTF_ and non-UAnimSequence).
        var pool = new List<string>();
        foreach (var k in allFileKeys)
        {
            string n = NormKey(k);
            if (!n.EndsWith(".uasset")) continue;
            string fn = n.Substring(n.LastIndexOf('/') + 1).Replace(".uasset", "");
            if (fn.StartsWith("am_") || fn.StartsWith("bs_") || fn.StartsWith("ntf_") || n.Contains("/montage/")) continue;
            bool inChar = n.StartsWith($"characters/girl/{gl}/anim/") || n.StartsWith($"characters/girl/{gl}/animpart00/");
            bool inFace = isFace && n.StartsWith("characters/commonface/") && n.Contains(gl);
            if (inChar || inFace) pool.Add(PkgPathOfKey(k));
        }

        // Priority categories -> base names. Round-robin one per category first, then fill remaining up to maxCount.
        string[] pri = isFace
            ? new[] { "show_idle", "face_idle", "idle", "blink", "smile", "sayhello", "standby", "stand" }
            : new[] { "base_idle01", "base_walk_loop", "base_run_loop", "aim_stand", "shoot_stand", "reloadstand", "skill01", "skill03", "sayhello", "show_idle01", "ui_login01", "ui_stand01", "base_rush_loop", "dodge", "roll" };

        var ordered = new List<(int score, string pkg, string name, string cat)>();
        foreach (var p in pool)
        {
            string pl = p.ToLowerInvariant();
            string name = pl.Substring(pl.LastIndexOf('/') + 1);
            bool isAdd = Regex.IsMatch(name, @"(_add$|_add_|shoot_add|aim_shoot_add)");
            int priIdx = -1;
            for (int i = 0; i < pri.Length; i++) if (name.Contains(pri[i])) { priIdx = i; break; }
            if (priIdx < 0) continue;
            int score = 2000 - priIdx * 40 - (isAdd ? 600 : 0);
            // Penalize bunker/turn variants so base action wins its category.
            if (name.Contains("bunker")) score -= 120;
            if (Regex.IsMatch(name, @"turn_[lr]\d")) score -= 200;
            // Exact base_idle01 / aim_stand / shoot_stand endings score higher than sub-variants.
            if (Regex.IsMatch(name, @"(^|_)(base_idle01|base_walk_loop|base_run_loop|aim_stand|shoot_stand|show_idle01)$")) score += 35;
            if (!isFace)
            {
                if (pl.Contains("/wp04a/")) score += 10;
                if (name.Contains("skill01_a") || name.EndsWith("_skill03")) score += 15;
            }
            else
            {
                // Prefer base girl001 face packages, avoid costume variants like girl001b_02 and heavy manifestation scenes.
                if (name.StartsWith("girl001b") || name.Contains("girl001_02") || name.Contains("girl001a")) score -= 500;
                if (name.Contains("_ma_")) score -= 300;
                if (pl.Contains("commonface/girl001_com01") || pl.Contains("commonface/girl001/")) score += 40;
            }
            string[] bodyCats = { "idle", "walk", "run", "aim", "shoot", "reload", "skill01", "skill03", "sayhello", "show_idle01", "login", "ui_stand", "rush", "dodge", "roll" };
            string cat = isFace ? (priIdx <= 2 ? "face_idle" : pri[priIdx]) : bodyCats[priIdx];
            ordered.Add((score, p, name, cat));
        }
        ordered = ordered.OrderByDescending(x => x.score).ThenBy(x => x.name, StringComparer.Ordinal).ToList();

        var acceptedClips = new List<(string name, List<(int node, float[] times, float[] quat, float[] pos)> tracks, string pkg, string path, int overlap, int frames, float fps, float duration, int seqTracks)>();
        var usedCats = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var targetBoneList = BoneNamesOf(mesh);
        // Preload body bone names if face pass (to know pure-face bone overlap, informational only).
        HashSet<string> bodyBones = null;
        if (isFace)
        {
            var bf = FindSkmPackage(group.ToLowerInvariant(), "body", out _);
            if (bf != null && TryLoadAsset<USkeletalMesh>(bf, out var bmTmp)) bodyBones = new HashSet<string>(BoneNamesOf(bmTmp), StringComparer.OrdinalIgnoreCase);
        }

        var gltfJson = ReadGlbJson(File.ReadAllBytes(baseGlbAbs));
        var jsonNodes = (JArray)gltfJson["nodes"];
        var nodeMap = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
        for (int i = 0; i < jsonNodes.Count; i++)
        {
            string nn = jsonNodes[i]["name"]?.ToString();
            if (!string.IsNullOrEmpty(nn) && !nodeMap.ContainsKey(nn)) nodeMap[nn] = i;
        }

        int fallbackTried = 0;
        foreach (var item in ordered)
        {
            if (acceptedClips.Count >= maxCount) break;
            bool catAlready = usedCats.Contains(item.cat);
            // First pass: only new categories. Second pass (once most categories exhausted): fill remaining slots.
            if (catAlready && fallbackTried > ordered.Count * 2) { }
            try
            {
                if (!TryLoadAsset<UAnimSequence>(item.pkg, out var anim)) continue;
                if (anim.Skeleton == null || !anim.Skeleton.TryLoad<USkeleton>(out var asSkel)) continue;
                var skBones = asSkel.ReferenceSkeleton.FinalRefBoneInfo.Select(b => b.Name.ToString()).Where(x => !string.IsNullOrEmpty(x)).ToList();
                int inter = skBones.Count(b => meshBones.Contains(b));
                double overlap = skBones.Count > 0 ? (double)inter / skBones.Count : 0;
                double covTarget = meshBones.Count > 0 ? (double)inter / meshBones.Count : 0;
                if (isFace) { if (overlap < 0.75) continue; }
                else { if (overlap < 0.75 && covTarget < 0.75) continue; }
                if (catAlready && acceptedClips.Count < Math.Min(maxCount, 12)) continue;
                if (catAlready) fallbackTried++;

                var cset = targetSkel.ConvertAnims(anim);
                if (cset.Sequences.Count == 0) continue;
                var seq = cset.Sequences[0];
                int numFrames = seq.NumFrames > 1 ? seq.NumFrames : Math.Max(1, anim.NumFrames);
                float fps = seq.FramesPerSecond > 0 ? seq.FramesPerSecond : 30f;
                float duration = anim.SequenceLength > 0 ? anim.SequenceLength : numFrames / fps;
                var refSkel = targetSkel.ReferenceSkeleton;
                var times = new float[numFrames];
                for (int f = 0; f < numFrames; f++) times[f] = f / fps;
                var tracks = new List<(int node, float[] times, float[] quat, float[] pos)>();
                int nTracks = Math.Min(seq.Tracks.Count, refSkel.FinalRefBoneInfo.Length);
                for (int bi = 0; bi < nTracks; bi++)
                {
                    string bname = refSkel.FinalRefBoneInfo[bi].Name.ToString();
                    if (string.IsNullOrEmpty(bname) || !nodeMap.TryGetValue(bname, out int nodeIdx)) continue;
                    var track = seq.Tracks[bi];
                    if (track == null || (track.KeyQuat.Length == 0 && track.KeyPos.Length == 0)) continue;
                    var refPose = refSkel.FinalRefBonePose[bi];
                    var qArr = new float[numFrames * 4];
                    var pArr = new float[numFrames * 3];
                    float prevQx = 0, prevQy = 0, prevQz = 0, prevQw = 1;
                    float maxPosM = 0f;
                    for (int f = 0; f < numFrames; f++)
                    {
                        FQuat q = refPose.Rotation; FVector pos = refPose.Translation; FVector sc = refPose.Scale3D;
                        try { track.GetBoneTransform(f, numFrames, ref q, ref pos, ref sc); } catch { }
                        float qx = q.X, qy = q.Z, qz = q.Y, qw = -q.W;
                        float nrm = MathF.Sqrt(qx * qx + qy * qy + qz * qz + qw * qw);
                        if (nrm > 1e-8f) { qx /= nrm; qy /= nrm; qz /= nrm; qw /= nrm; } else { qx = 0; qy = 0; qz = 0; qw = 1; }
                        if (f > 0 && (qx * prevQx + qy * prevQy + qz * prevQz + qw * prevQw) < 0) { qx = -qx; qy = -qy; qz = -qz; qw = -qw; }
                        prevQx = qx; prevQy = qy; prevQz = qz; prevQw = qw;
                        int qo = f * 4;
                        qArr[qo] = qx; qArr[qo + 1] = qy; qArr[qo + 2] = qz; qArr[qo + 3] = qw;
                        float tx = pos.X * 0.01f, ty = pos.Z * 0.01f, tz = pos.Y * 0.01f;
                        int po = f * 3;
                        pArr[po] = tx; pArr[po + 1] = ty; pArr[po + 2] = tz;
                        maxPosM = Math.Max(maxPosM, Math.Max(Math.Abs(tx), Math.Max(Math.Abs(ty), Math.Abs(tz))));
                    }
                    tracks.Add((nodeIdx, times, qArr, pArr));
                    if (maxPosM > 12f) warnings.Add($"large translation ({maxPosM:F2} m) in {item.name} bone {bname}");
                }
                if (tracks.Count == 0) continue;
                usedCats.Add(item.cat);
                acceptedClips.Add((item.name, tracks, item.pkg, SafeObjPath(anim), (int)Math.Round(overlap * 100), numFrames, fps, duration, seq.Tracks.Count));
            }
            catch (Exception ex) { warnings.Add($"anim candidate/convert failed {item.pkg}: {ex.GetType().Name}: {ex.Message}"); }
        }

        var verifiedEntries = new List<JObject>();
        foreach (var c in acceptedClips)
        {
            verifiedEntries.Add(new JObject
            {
                ["clip_name"] = c.name,
                ["package_path"] = c.pkg,
                ["object_path"] = c.path,
                ["target_skeleton"] = targetSkelPath,
                ["frames"] = c.frames,
                ["fps"] = c.fps,
                ["duration_s"] = c.duration,
                ["track_bones_mapped"] = c.tracks.Count,
                ["animsequence_track_count"] = c.seqTracks,
                ["bone_name_overlap_pct"] = c.overlap,
                ["converter"] = "CUE4Parse UAnimSequence.ConvertAnims -> local TRS -> CUE4Parse Gltf SwapYZ basis -> GLB animation channels (no inverse-rest double multiply)"
            });
        }
        var animRecords = acceptedClips.Select(c => (c.name, c.tracks, (JObject)null)).ToList();

        string meshRel = $"{group}/meshes/{Path.GetFileName(baseGlbAbs)}";
        string animGlbRel = $"{group}/meshes/{group}_{(isFace ? "face" : "body")}_anims.glb";
        string animGlbAbs = Path.Combine(groupDir, "meshes", group + (isFace ? "_face_anims.glb" : "_body_anims.glb"));
        bool ok = false;
        long bytes = 0; string sha = null;
        try
        {
            if (animRecords.Count > 0)
            {
                var animGlb = AppendAnimationsToGlb(File.ReadAllBytes(baseGlbAbs), animRecords);
                File.WriteAllBytes(animGlbAbs, animGlb);
                bytes = new FileInfo(animGlbAbs).Length;
                sha = Sha256Bytes(animGlb);
                ok = bytes > 0 && File.Exists(animGlbAbs);
            }
        }
        catch (Exception ex) { warnings.Add($"write multi-clip GLB failed: {ex}"); }

        var filesList = new JArray { meshRel };
        if (ok) filesList.Add(animGlbRel);
        assets.Add(new JObject
        {
            ["type"] = type,
            ["status"] = ok ? "exported" : "failed",
            ["ok"] = ok,
            ["package_path"] = targetSkelPath,
            ["file"] = ok ? animGlbRel : null,
            ["mesh_reference_file"] = meshRel,
            ["files"] = filesList,
            ["format"] = "glb (base skeleton/mesh GLB + embedded glTF animation clips)",
            ["bytes"] = bytes,
            ["sha256"] = sha,
            ["skeleton_path"] = targetSkelPath,
            ["bone_count"] = meshBones.Count,
            ["clip_count"] = verifiedEntries.Count,
            ["clips"] = new JArray(verifiedEntries.ToArray()),
            ["unresolved_count"] = unresolved.Count
        });
    }

    static float prevQx, prevQy, prevQz, prevQw;

    static string Sha256File(string p) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(p))).ToLowerInvariant();
    static string Sha256Bytes(byte[] b) => Convert.ToHexString(SHA256.HashData(b)).ToLowerInvariant();

    // ---------------- Minimal GLB JSON/BIN append helper ----------------
    static JObject ReadGlbJson(byte[] glb)
    {
        using var ms = new MemoryStream(glb);
        using var br = new BinaryReader(ms);
        uint magic = br.ReadUInt32(); uint ver = br.ReadUInt32(); uint total = br.ReadUInt32();
        uint jlen = br.ReadUInt32(); uint jtype = br.ReadUInt32();
        byte[] jb = br.ReadBytes((int)jlen);
        return JObject.Parse(Encoding.UTF8.GetString(jb).TrimEnd('\0', ' '));
    }

    static byte[] AppendAnimationsToGlb(byte[] baseGlb, List<(string name, List<(int node, float[] times, float[] quat, float[] pos)> tracks, JObject meta)> anims)
    {
        using var ms = new MemoryStream(baseGlb);
        using var br = new BinaryReader(ms);
        uint magic = br.ReadUInt32(); uint ver = br.ReadUInt32(); uint total = br.ReadUInt32();
        if (magic != 0x46546C67) throw new InvalidDataException("not glb");
        uint jlen = br.ReadUInt32(); uint jtype = br.ReadUInt32();
        var gltf = JObject.Parse(Encoding.UTF8.GetString(br.ReadBytes((int)jlen)).TrimEnd('\0', ' '));
        uint blen = br.ReadUInt32(); uint btype = br.ReadUInt32();
        byte[] origBin = blen > 0 ? br.ReadBytes((int)blen) : Array.Empty<byte>();
        var bin = new List<byte>(origBin.Length + 1024 * 1024);
        bin.AddRange(origBin);
        if (gltf["bufferViews"] is not JArray bviews) { bviews = new JArray(); gltf["bufferViews"] = bviews; }
        if (gltf["accessors"] is not JArray accessors) { accessors = new JArray(); gltf["accessors"] = accessors; }
        var gltfAnims = new JArray();

        int AddAccessor(float[] data, string type, bool minmax)
        {
            while (bin.Count % 4 != 0) bin.Add(0);
            int off = bin.Count;
            byte[] raw = new byte[data.Length * 4];
            Buffer.BlockCopy(data, 0, raw, 0, raw.Length);
            bin.AddRange(raw);
            bviews.Add(new JObject { ["buffer"] = 0, ["byteOffset"] = off, ["byteLength"] = raw.Length });
            int bvIdx = bviews.Count - 1;
            var acc = new JObject { ["bufferView"] = bvIdx, ["componentType"] = 5126, ["count"] = type == "SCALAR" ? data.Length : data.Length / (type == "VEC3" ? 3 : 4), ["type"] = type };
            if (minmax)
            {
                float mn = data.Min(), mx = data.Max();
                acc["min"] = new JArray(mn); acc["max"] = new JArray(mx);
            }
            accessors.Add(acc);
            return accessors.Count - 1;
        }

        foreach (var (name, tracks, _) in anims)
        {
            var animObj = new JObject { ["name"] = name, ["samplers"] = new JArray(), ["channels"] = new JArray() };
            var samplers = (JArray)animObj["samplers"]; var channels = (JArray)animObj["channels"];
            foreach (var t in tracks)
            {
                int tAcc = AddAccessor(t.times, "SCALAR", true);
                int rAcc = AddAccessor(t.quat, "VEC4", false);
                int pAcc = AddAccessor(t.pos, "VEC3", false);
                int s1 = samplers.Count;
                samplers.Add(new JObject { ["input"] = tAcc, ["interpolation"] = "LINEAR", ["output"] = rAcc });
                channels.Add(new JObject { ["sampler"] = s1, ["target"] = new JObject { ["node"] = t.node, ["path"] = "rotation" } });
                int s2 = samplers.Count;
                samplers.Add(new JObject { ["input"] = tAcc, ["interpolation"] = "LINEAR", ["output"] = pAcc });
                channels.Add(new JObject { ["sampler"] = s2, ["target"] = new JObject { ["node"] = t.node, ["path"] = "translation" } });
            }
            gltfAnims.Add(animObj);
        }
        gltf["animations"] = gltfAnims;
        gltf["buffers"] = new JArray(new JObject { ["byteLength"] = bin.Count });
        while (bin.Count % 4 != 0) bin.Add(0);
        gltf["buffers"][0]["byteLength"] = bin.Count;

        byte[] jb = Encoding.UTF8.GetBytes(gltf.ToString(Formatting.None));
        int oldL = jb.Length; int padTo = ((oldL + 3) / 4) * 4; Array.Resize(ref jb, padTo); for (int z = oldL; z < padTo; z++) jb[z] = 32;
        // fix last padding to space
        using var outMs = new MemoryStream();
        using var bw = new BinaryWriter(outMs);
        uint totalLen = (uint)(12 + 8 + jb.Length + 8 + bin.Count);
        bw.Write(0x46546C67u); bw.Write(2u); bw.Write(totalLen);
        bw.Write((uint)jb.Length); bw.Write(0x4E4F534Au); bw.Write(jb);
        bw.Write((uint)bin.Count); bw.Write(0x004E4942u); bw.Write(bin.ToArray());
        bw.Flush();
        return outMs.ToArray();
    }
}





