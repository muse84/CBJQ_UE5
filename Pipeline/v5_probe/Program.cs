using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using CUE4Parse;
using CUE4Parse.Encryption.Aes;
using CUE4Parse.FileProvider;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Versions;
using Newtonsoft.Json;

namespace V5Probe
{
    public static class Program
    {
        private const string PakDir = @"D:\cbjq\game\Game\snowbreak\game\Game\Content\Paks";
        private const string AesKey = "0xC14735FB5A872D2AFA76A5C38521AB8B8E21072C08525B913307608BD1182FA7";

        public static void Main(string[] args)
        {
            var outDir = args.Length > 0 ? args[0] : @"G:\CBJQ_UE5\Evidence\m6\mainmenu\v5\dump";
            Directory.CreateDirectory(outDir);
            var provider = new DefaultFileProvider(PakDir, SearchOption.TopDirectoryOnly, new VersionContainer(EGame.GAME_Snowbreak), StringComparer.OrdinalIgnoreCase);
            provider.Initialize();
            provider.SubmitKey(new FGuid(), new FAesKey(AesKey));
            Console.WriteLine("FILES " + provider.Files.Count);
            var all = provider.Files.Keys.OrderBy(k => k).ToArray();
            File.WriteAllLines(Path.Combine(outDir, "files_all.txt"), all);

            // find mode: args[1] == "find" followed by substrings
            if (args.Length >= 2 && args[1] == "find")
            {
                for (int i = 2; i < args.Length; ++i)
                {
                    var sub = args[i].ToLowerInvariant();
                    var hits = all.Where(k => k.ToLowerInvariant().Contains(sub)).ToArray();
                    Console.WriteLine("== " + sub + " : " + hits.Length);
                    foreach (var h in hits.Take(80)) Console.WriteLine("  " + h);
                }
                return;
            }
            // dump mode: args[1] == "dump", args[2] = package key (exact, case-insensitive search), args[3] = out json name
            if (args.Length >= 4 && args[1] == "dump")
            {
                DumpOne(provider, args[2], Path.Combine(outDir, args[3]));
                return;
            }
            // dumpmany: args[1] == "dumpmany", args[2] = substring, args[3] = folder, max args[4]
            if (args.Length >= 4 && args[1] == "dumpmany")
            {
                int max = args.Length >= 5 ? int.Parse(args[4]) : 5;
                var sub = args[2].ToLowerInvariant();
                var hits = all.Where(k => k.ToLowerInvariant().Contains(sub)).Take(max).ToArray();
                foreach (var h in hits)
                {
                    var fn = Path.Combine(args[3], Path.GetFileName(h) + ".json");
                    DumpOne(provider, h, fn);
                }
                return;
            }
        }

        private static void DumpOne(DefaultFileProvider provider, string key, string outFile)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(outFile));
            try
            {
                var path = provider.Files.Keys.FirstOrDefault(k => string.Equals(k, key, StringComparison.OrdinalIgnoreCase))
                           ?? provider.Files.Keys.FirstOrDefault(k => k.Equals(key, StringComparison.OrdinalIgnoreCase));
                if (path == null) { Console.WriteLine("MISSING " + key); return; }
                var pkg = provider.LoadPackage(path);
                var exports = pkg.GetExports();
                var json = JsonConvert.SerializeObject(exports, Formatting.Indented, new JsonSerializerSettings { ReferenceLoopHandling = ReferenceLoopHandling.Ignore, MaxDepth = 64 });
                File.WriteAllText(outFile, json);
                Console.WriteLine("DUMPED " + path + " bytes=" + json.Length);
            }
            catch (Exception e)
            {
                Console.WriteLine("ERR " + key + " : " + e.GetType().Name + " " + e.Message);
                File.WriteAllText(outFile + ".err.txt", e.ToString());
            }
        }
    }
}
