using CUE4Parse.Compression;
using CUE4Parse.Encryption.Aes;
using CUE4Parse.FileProvider;
using CUE4Parse.MappingsProvider.Usmap;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Versions;
using Newtonsoft.Json;

// Dumps VALORANT weapon recoil/camera/movement specs from your OWN game install, so the
// recoil loader can be generated locally. No game data is bundled with this repo.
//
// These three inputs change every VALORANT patch. Set them as environment variables, or
// edit the fallbacks below. The AES key and the .usmap mappings come from FModel
// (https://fmodel.app) pointed at your VALORANT install.
//   VALORANT_PAKS   e.g. C:\Riot Games\VALORANT\live\ShooterGame\Content\Paks
//   VALORANT_USMAP  path to <build>_zs.usmap
//   VALORANT_AES    0x...  (the main AES key for your build)
string PaksDir = Environment.GetEnvironmentVariable("VALORANT_PAKS")
    ?? @"C:\Riot Games\VALORANT\live\ShooterGame\Content\Paks";
string Usmap = Environment.GetEnvironmentVariable("VALORANT_USMAP") ?? "";
string AesKey = Environment.GetEnvironmentVariable("VALORANT_AES") ?? "";

if (string.IsNullOrWhiteSpace(Usmap) || string.IsNullOrWhiteSpace(AesKey))
{
    Console.Error.WriteLine("Set VALORANT_USMAP and VALORANT_AES (and VALORANT_PAKS if not default). See README.");
    return 1;
}

var outDir = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", "out"));
Directory.CreateDirectory(outDir);

// ---- Oodle (pak decompression) ----
var oodle = OodleHelper.OodleFileName;
if (!File.Exists(oodle)) { Console.WriteLine($"Downloading Oodle ({oodle})..."); OodleHelper.DownloadOodleDll(); }
OodleHelper.Initialize(oodle);
Console.WriteLine("Oodle ready.");

// ---- provider ----
var provider = new DefaultFileProvider(PaksDir, SearchOption.TopDirectoryOnly, true,
    new VersionContainer(EGame.GAME_Valorant));
provider.MappingsContainer = new FileUsmapTypeMappingsProvider(Usmap, StringComparer.OrdinalIgnoreCase);
provider.Initialize();
provider.SubmitKey(new FGuid(), new FAesKey(AesKey));
provider.PostMount();
Console.WriteLine($"Mounted files: {provider.Files.Count}");

// ---- candidates: Equippables/Guns/<Cat>/<Weapon>/<Asset>.uasset (3 segments), <300KB (skip meshes) ----
const string prefix = "ShooterGame/Content/Equippables/Guns/";
var candidates = provider.Files
    .Where(kv => kv.Key.StartsWith(prefix, StringComparison.OrdinalIgnoreCase)
              && kv.Key.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase)
              && kv.Key.Substring(prefix.Length).Split('/').Length == 3
              && kv.Value.Size < 300_000)
    .Select(kv => kv.Key).OrderBy(k => k).ToList();
Console.WriteLine($"Candidates (3 segments, <300KB): {candidates.Count}");

var settings = new JsonSerializerSettings { Formatting = Formatting.Indented };
int dumped = 0;
foreach (var p in candidates)
{
    try
    {
        var pkg = provider.LoadPackage(p);
        var json = JsonConvert.SerializeObject(pkg.GetExports().ToList(), settings);
        if (!json.Contains("PitchRecoil")) continue; // only the base asset with FiringSpec
        var seg = p.Substring(prefix.Length).Split('/');
        File.WriteAllText(Path.Combine(outDir, $"{seg[1]}__{Path.GetFileNameWithoutExtension(seg[2])}.json"), json);
        dumped++;
        Console.WriteLine($"  OK {seg[1],-16} <- {p.Substring(prefix.Length)}");
    }
    catch (Exception ex) { Console.WriteLine($"  skip {p.Substring(prefix.Length)}: {ex.GetType().Name} {ex.Message}"); }
}
Console.WriteLine($"Done. {dumped} weapons -> {outDir}");

// ---- 2nd pass: external movement/tagging/landing curves (from curve_paths.txt) ----
var curvesListPath = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", "curve_paths.txt"));
if (File.Exists(curvesListPath))
{
    var curvesOut = Path.Combine(outDir, "curves");
    Directory.CreateDirectory(curvesOut);
    int cok = 0, cfail = 0;
    foreach (var raw in File.ReadAllLines(curvesListPath))
    {
        var op = raw.Trim();
        if (op.Length == 0) continue;
        var noExport = op.Contains('.') ? op.Substring(0, op.LastIndexOf('.')) : op; // /Game/X.0 -> /Game/X
        var gamePath = noExport.StartsWith("/Game/") ? noExport.Substring("/Game/".Length) : noExport.TrimStart('/');
        var name = Path.GetFileNameWithoutExtension(gamePath);
        try
        {
            var pkg = provider.LoadPackage("ShooterGame/Content/" + gamePath + ".uasset");
            File.WriteAllText(Path.Combine(curvesOut, name + ".json"), JsonConvert.SerializeObject(pkg.GetExports().ToList(), settings));
            cok++;
        }
        catch (Exception ex) { Console.WriteLine($"  curve skip {name}: {ex.GetType().Name} {ex.Message}"); cfail++; }
    }
    Console.WriteLine($"Curves: {cok} ok, {cfail} failed -> {curvesOut}");
}
return 0;
