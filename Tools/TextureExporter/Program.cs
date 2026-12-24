using System.Text;
using CUE4Parse.Compression;
using CUE4Parse.Encryption.Aes;
using CUE4Parse.FileProvider;
using CUE4Parse.GameTypes.Snowbreak.Encryption.Aes;
using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Versions;
using CUE4Parse_Conversion.Textures;
using CUE4Parse_Conversion.Options;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

Console.OutputEncoding = Encoding.UTF8;
if (args.Length < 2) { Console.Error.WriteLine("usage: TextureExporter <outdir> <materials_dir1> [materials_dir2...]"); return 2; }
string outDir = args[0]; Directory.CreateDirectory(outDir);
string pngDir = Path.Combine(outDir, "png"); Directory.CreateDirectory(pngDir);
string baseDir = AppContext.BaseDirectory;
ZlibHelper.Initialize(Path.Combine(baseDir, "zlib-ng2.dll"));
var versions = new VersionContainer(EGame.GAME_Snowbreak, ETexturePlatform.DesktopMobile);
var paks = @"D:\cbjq\game\Game\snowbreak\game\Game\Content\Paks";
var provider = new DefaultFileProvider(paks, SearchOption.AllDirectories, versions, StringComparer.OrdinalIgnoreCase);
provider.Initialize();
provider.SubmitKey(new FGuid(), new FAesKey("0xC14735FB5A872D2AFA76A5C38521AB8B8E21072C08525B913307608BD1182FA7"));
provider.Mount();

string CleanPath(string raw) {
    if (string.IsNullOrWhiteSpace(raw)) return "";
    string s = raw.Trim().Trim('\'', '"');
    if (s.StartsWith("'")) { int q1 = s.IndexOf('\'', 1); if (q1 > 1) s = s.Substring(1, q1 - 1); }
    int p = s.IndexOf("/Game/"); if (p >= 0) s = s.Substring(p); else if (s.StartsWith("Game/Content/")) s = "/Game/" + s.Substring("Game/Content/".Length); else if (s.StartsWith("Game/")) s = "/" + s.Substring("Game/".Length);
    if (s.EndsWith(".uasset")) s = s.Substring(0, s.Length - 7);
    int slash = s.LastIndexOf('/'); string last = s.Substring(slash + 1);
    int dot = last.LastIndexOf('.');
    if (dot > 0) { string suffix = last.Substring(dot + 1); if (int.TryParse(suffix, out _) || suffix == last.Substring(0, dot)) s = s.Substring(0, slash + 1 + dot); }
    return s;
}
string ExtractPath(JToken? t) {
    if (t == null || t.Type == JTokenType.Null) return "";
    if (t is JValue v && v.Value is string st) return CleanPath(st);
    if (t is JObject o) {
        foreach (var key in new[] { "ParameterValue", "ObjectPath", "Value", "Tag" }) {
            if (o.TryGetValue(key, out var c)) { string r = ExtractPath(c); if (!string.IsNullOrEmpty(r)) return r; }
        }
        foreach (var kv in o.Properties()) { string r = ExtractPath(kv.Value); if (!string.IsNullOrEmpty(r)) return r; }
    }
    return "";
}
var refs = new Dictionary<string, List<string>>();
foreach (var mdir in args.Skip(1)) {
    string mf = Path.Combine(mdir, "manifest.jsonl");
    if (!File.Exists(mf)) { Console.WriteLine("SKIP missing manifest " + mf); continue; }
    foreach (var line in File.ReadLines(mf)) {
        if (string.IsNullOrWhiteSpace(line)) continue;
        var j = JObject.Parse(line); string owner = (string?)j["instancePackage"] ?? "unknown";
        if (j["resolved"]?["textures"] is not JObject texObj) continue;
        foreach (var kv in texObj.Properties()) {
            string p = ExtractPath(kv.Value); if (string.IsNullOrEmpty(p)) continue;
            if (!refs.TryGetValue(p, out var l)) refs[p] = l = new List<string>();
            l.Add(owner + ":" + kv.Name);
        }
    }
}
Console.WriteLine("Unique texture paths from manifests: " + refs.Count);
var options = new ExportOptions(texturePlatform: versions.Platform, textureFormat: ETextureFormat.Png);
var rows = new JArray(); int ok = 0, fail = 0;
foreach (var kv in refs.OrderBy(x => x.Key, StringComparer.OrdinalIgnoreCase)) {
    string p = kv.Key; string leaf = p.Substring(p.LastIndexOf('/') + 1); string hash = Convert.ToHexString(System.Security.Cryptography.SHA1.HashData(System.Text.Encoding.UTF8.GetBytes(p)))[..10].ToLowerInvariant();
    string pngName = leaf + "_" + hash + ".png"; string dest = Path.Combine(pngDir, pngName);
    try {
        UTexture2D? tex = null;
        try { tex = provider.LoadPackageObject<UTexture2D>(p); } catch { }
        if (tex == null) { var pkg = provider.LoadPackage(p); tex = pkg.GetExports().OfType<UTexture2D>().FirstOrDefault(); }
        if (tex == null) throw new Exception("No UTexture2D export in package");
        var bitmap = tex.Decode(options); if (bitmap == null) throw new Exception("Decode null");
        var png = bitmap.Encode(options, out _); File.WriteAllBytes(dest, png);
        bool? srgbProp = null; try { var pi = tex.GetType().GetProperty("SRGB"); if (pi != null) srgbProp = (bool)pi.GetValue(tex)!; } catch { }
        string kind = (kv.Value.Any(x => x.Contains("Normal", StringComparison.OrdinalIgnoreCase)) || leaf.EndsWith("_n", StringComparison.OrdinalIgnoreCase)) ? "normal" : (srgbProp == false ? "mask" : "color");
        rows.Add(new JObject { ["package"] = p, ["leaf"] = leaf, ["file"] = dest, ["kind"] = kind, ["srgb"] = srgbProp, ["width"] = tex.PlatformData?.SizeX ?? 0, ["height"] = tex.PlatformData?.SizeY ?? 0, ["usedBy"] = new JArray(kv.Value.Distinct().Take(20).ToArray()), ["ok"] = true });
        ok++;
    } catch (Exception ex) {
        rows.Add(new JObject { ["package"] = p, ["ok"] = false, ["error"] = ex.Message, ["usedBy"] = new JArray(kv.Value.Take(10).ToArray()) }); fail++;
        Console.WriteLine("FAIL " + p + " " + ex.Message);
    }
}
File.WriteAllText(Path.Combine(outDir, "textures_map.json"), JsonConvert.SerializeObject(new { ok = fail == 0, count = rows.Count, success = ok, failed = fail, textures = rows }, Formatting.Indented));
Console.WriteLine($"Texture export done: ok={ok} fail={fail} map={Path.Combine(outDir, "textures_map.json")}");
return fail == 0 ? 0 : 1;
