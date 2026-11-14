using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.Runtime.InteropServices;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using Emgu.CV;
using Emgu.CV.CvEnum;
using UVtools.Core.FileFormats;
using UVtools.Core.Operations;

public static class Probe
{
    public enum Status { Success, InvalidArgument, UnsupportedFormat, Failure, LayerOutOfRange, NotFound, InvalidArchive, AlreadyExists, UnsupportedOutputFormat, ConversionRejected, UnrecognizedArchive, PermissionDenied }
    static readonly object Sync = new();
    const long MaxSl1ConfigBytes = 1024 * 1024;

    [UnmanagedCallersOnly(EntryPoint = "uv_has_culture_data")]
    public static int HasCultureData()
    {
        try { return CultureInfo.GetCultures(CultureTypes.SpecificCultures).Any(culture => !string.IsNullOrEmpty(culture.Name)) ? 1 : 0; }
        catch { return 0; }
    }

    static void ReadSl1StoredValues(string path, out double? seconds, out double? milliliters)
    {
        seconds = null;
        milliliters = null;
        using var zip = ZipFile.OpenRead(path);
        var entries = zip.Entries.Where(entry => entry.Name == SL1File.IniConfig).Take(2).ToArray();
        if (entries.Length != 1 || entries[0].Length > MaxSl1ConfigBytes) return;
        using var reader = new StreamReader(entries[0].Open());
        int secondsCount = 0, materialCount = 0;
        while (reader.ReadLine() is { } line)
        {
            var parts = line.Split('=', 2, StringSplitOptions.TrimEntries);
            if (parts.Length != 2) continue;
            if (parts[0].Equals("printTime", StringComparison.OrdinalIgnoreCase))
            {
                secondsCount++;
                seconds = secondsCount == 1 && double.TryParse(parts[1], NumberStyles.Float, CultureInfo.InvariantCulture, out var value) && double.IsFinite(value) && value >= 0 ? value : null;
            }
            else if (parts[0].Equals("usedMaterial", StringComparison.OrdinalIgnoreCase))
            {
                materialCount++;
                milliliters = materialCount == 1 && double.TryParse(parts[1], NumberStyles.Float, CultureInfo.InvariantCulture, out var value) && double.IsFinite(value) && value >= 0 ? value : null;
            }
        }
    }

    static int UnrecognizedStatus(string path)
    {
        FileFormat.GetFileNameStripExtensions(path, out var extension);
        return string.IsNullOrEmpty(extension) ? (int)Status.UnsupportedFormat : (int)Status.UnrecognizedArchive;
    }

    static unsafe int ErrorStatus(Exception exception, byte** error)
    {
        if (error is not null)
        {
            var message = Encoding.UTF8.GetBytes(exception.Message + "\0");
            *error = (byte*)Marshal.AllocHGlobal(message.Length);
            Marshal.Copy(message, 0, (nint)(*error), message.Length);
        }
        return exception switch
        {
            FileNotFoundException or DirectoryNotFoundException => (int)Status.NotFound,
            UnauthorizedAccessException => (int)Status.PermissionDenied,
            InvalidDataException or FileLoadException => (int)Status.InvalidArchive,
            _ => (int)Status.Failure,
        };
    }

    [UnmanagedCallersOnly(EntryPoint = "uv_open_metadata")]
    public static unsafe int OpenMetadata(byte* file, int full, uint* layers, float* seconds,
        float* ml, int* hasVolume, float* volumeMl, float* recalculatedMl, int* storedFields, double* storedSeconds, double* storedMl, byte** error)
    {
        lock (Sync) return ReadMetadata(file, full, layers, seconds, ml, hasVolume, volumeMl, recalculatedMl, storedFields, storedSeconds, storedMl, error);
    }

    static unsafe int ReadMetadata(byte* file, int full, uint* layers, float* seconds,
        float* ml, int* hasVolume, float* volumeMl, float* recalculatedMl, int* storedFields, double* storedSeconds, double* storedMl, byte** error)
    {
        if (error is not null) *error = null;
        try
        {
            var path = Marshal.PtrToStringUTF8((nint)file);
            if (path is null || layers is null || seconds is null || ml is null || hasVolume is null || volumeMl is null || recalculatedMl is null || storedFields is null || storedSeconds is null || storedMl is null || error is null) return (int)Status.InvalidArgument;
            *storedFields = 0;
            var directory = Directory.CreateTempSubdirectory("slicer-uvtools-");
            try
            {
                var copy = Path.Combine(directory.FullName, Path.GetFileName(path));
                File.Copy(path, copy);
                FileFormat.GetFileNameStripExtensions(copy, out var extension);
                if (FileFormat.FindByExtensionOrFilePath(extension) is SL1File)
                {
                    ReadSl1StoredValues(copy, out var savedSeconds, out var savedMl);
                    if (savedSeconds.HasValue) { *storedFields |= 1; *storedSeconds = savedSeconds.Value; }
                    if (savedMl.HasValue) { *storedFields |= 2; *storedMl = savedMl.Value; }
                }
                else if (FileFormat.FindByExtensionOrFilePath(copy) is CTBEncryptedFile)
                {
                    var settings = CTBEncryptedFile.ReadStoredSettings(copy);
                    *storedFields |= 1;
                    *storedSeconds = settings.PrintTime;
                    if (float.IsFinite(settings.MaterialMilliliters) && settings.MaterialMilliliters >= 0)
                    {
                        *storedFields |= 2;
                        *storedMl = settings.MaterialMilliliters;
                    }
                }
                else if (FileFormat.FindByExtensionOrFilePath(copy) is ChituboxFile)
                {
                    using var input = File.OpenRead(copy);
                    var header = UVtools.Core.Helpers.Deserialize<ChituboxFile.Header>(input);
                    *storedFields |= 1;
                    *storedSeconds = header.PrintTime;
                    var size = UVtools.Core.Helpers.Serializer.SizeOf(new ChituboxFile.PrintParameters());
                    if (header.PrintParametersOffsetAddress > 0 && header.PrintParametersSize >= size &&
                        (long)header.PrintParametersOffsetAddress + size <= input.Length)
                    {
                        input.Seek(header.PrintParametersOffsetAddress, SeekOrigin.Begin);
                        var parameters = UVtools.Core.Helpers.Deserialize<ChituboxFile.PrintParameters>(input);
                        if (float.IsFinite(parameters.VolumeMl) && parameters.VolumeMl >= 0)
                        {
                            *storedFields |= 2;
                            *storedMl = parameters.VolumeMl;
                        }
                    }
                }
                using var archive = FileFormat.Open(copy, full != 0 ? FileFormat.FileDecodeType.Full : FileFormat.FileDecodeType.Partial);
                if (archive is null) return UnrecognizedStatus(copy);
                *layers = archive.LayerCount;
                *seconds = archive.PrintTime;
                *ml = archive.MaterialMilliliters;
                *hasVolume = full != 0 && archive.DisplayWidth > 0 && archive.DisplayHeight > 0 &&
                    archive.ResolutionX > 0 && archive.ResolutionY > 0 && archive.LayerHeight > 0 ? 1 : 0;
                *volumeMl = *hasVolume != 0 ? archive.Volume / 1000f : 0;
                if (*hasVolume != 0) archive.MaterialMilliliters = -1;
                *recalculatedMl = *hasVolume != 0 ? archive.MaterialMilliliters : 0;
                return (int)Status.Success;
            }
            finally { directory.Delete(true); }
        }
        catch (Exception exception) { return ErrorStatus(exception, error); }
    }

    [UnmanagedCallersOnly(EntryPoint = "uv_convert")]
    public static unsafe int Convert(byte* file, byte* output, uint* layers, int* compared, uint* changedLayers, ulong* changedPixels, uint* maxDifference, byte** error)
    {
        lock (Sync) return ConvertArchive(file, output, layers, compared, changedLayers, changedPixels, maxDifference, error);
    }

    static unsafe int ConvertArchive(byte* file, byte* output, uint* layers, int* compared, uint* changedLayers, ulong* changedPixels, uint* maxDifference, byte** error)
    {
        if (error is not null) *error = null;
        string destination = null;
        try
        {
            var path = Marshal.PtrToStringUTF8((nint)file);
            destination = Marshal.PtrToStringUTF8((nint)output);
            if (path is null || destination is null || layers is null || compared is null || changedLayers is null || changedPixels is null || maxDifference is null || error is null) return (int)Status.InvalidArgument;
            *compared = 0;
            *changedLayers = 0;
            *changedPixels = 0;
            *maxDifference = 0;
            destination = Path.GetFullPath(destination);
            if (Path.Exists(destination)) return (int)Status.AlreadyExists;
            FileFormat.GetFileNameStripExtensions(destination, out var extension);
            var target = FileFormat.FindByExtensionOrFilePath(extension);
            if (target is null) return (int)Status.UnsupportedOutputFormat;
            var parent = Path.GetDirectoryName(destination) ?? throw new DirectoryNotFoundException();
            if (!Directory.Exists(parent)) throw new DirectoryNotFoundException(parent);
            var sourceDirectory = Directory.CreateTempSubdirectory("slicer-uvtools-");
            try
            {
                var copy = Path.Combine(sourceDirectory.FullName, Path.GetFileName(path));
                File.Copy(path, copy);
                using var archive = FileFormat.Open(copy, FileFormat.FileDecodeType.Full);
                if (archive is null) return UnrecognizedStatus(copy);
                var outputDirectory = Path.Combine(parent, ".slicer-uvtools-" + Guid.NewGuid().ToString("N"));
                Directory.CreateDirectory(outputDirectory);
                try
                {
                    var staged = Path.Combine(outputDirectory, Path.GetFileName(destination));
                    using var converted = archive.Convert(target, staged);
                    if (converted is null) return (int)Status.ConversionRejected;
                    *layers = converted.LayerCount;
                    using (var check = FileFormat.Open(staged, FileFormat.FileDecodeType.Full))
                    {
                        if (check is null) return (int)Status.UnsupportedOutputFormat;
                        if (archive.LayerCount == check.LayerCount && archive.ResolutionX == check.ResolutionX && archive.ResolutionY == check.ResolutionY)
                        {
                            *compared = 1;
                            for (uint index = 0; index < archive.LayerCount; index++)
                            {
                                using var before = archive.Layers[index].LayerMat;
                                using var after = check.Layers[index].LayerMat;
                                if (before.NumberOfChannels != 1 || after.NumberOfChannels != 1 || before.Depth != DepthType.Cv8U || after.Depth != DepthType.Cv8U || before.Size != after.Size)
                                {
                                    *compared = 0;
                                    break;
                                }
                                using var difference = new Mat();
                                CvInvoke.AbsDiff(before, after, difference);
                                var count = CvInvoke.CountNonZero(difference);
                                if (count > 0) (*changedLayers)++;
                                *changedPixels += (ulong)count;
                                double minimum = 0, maximum = 0;
                                Point minimumPosition = default, maximumPosition = default;
                                CvInvoke.MinMaxLoc(difference, ref minimum, ref maximum, ref minimumPosition, ref maximumPosition);
                                *maxDifference = Math.Max(*maxDifference, (uint)maximum);
                            }
                        }
                    }
                    File.Move(staged, destination, false);
                    return (int)Status.Success;
                }
                finally { Directory.Delete(outputDirectory, true); }
            }
            finally { sourceDirectory.Delete(true); }
        }
        catch (IOException) when (destination is not null && Path.Exists(destination))
        {
            return (int)Status.AlreadyExists;
        }
        catch (Exception exception) { return ErrorStatus(exception, error); }
    }

    [UnmanagedCallersOnly(EntryPoint = "uv_remove_empty_layers")]
    public static unsafe int RemoveEmptyLayers(byte* file, byte* output, uint* before, uint* after, float* heightBefore, float* heightAfter, float* secondsBefore, float* secondsAfter, uint** removed, uint* removedCount, byte** error)
    {
        lock (Sync) return RepairEmptyLayers(file, output, before, after, heightBefore, heightAfter, secondsBefore, secondsAfter, removed, removedCount, error);
    }

    static unsafe int RepairEmptyLayers(byte* file, byte* output, uint* before, uint* after, float* heightBefore, float* heightAfter, float* secondsBefore, float* secondsAfter, uint** removed, uint* removedCount, byte** error)
    {
        if (error is not null) *error = null;
        if (removed is not null) *removed = null;
        if (removedCount is not null) *removedCount = 0;
        bool published = false;
        string destination = null;
        try
        {
            var path = Marshal.PtrToStringUTF8((nint)file);
            destination = Marshal.PtrToStringUTF8((nint)output);
            if (path is null || destination is null || before is null || after is null || heightBefore is null || heightAfter is null || secondsBefore is null || secondsAfter is null || removed is null || removedCount is null || error is null) return (int)Status.InvalidArgument;
            destination = Path.GetFullPath(destination);
            if (Path.Exists(destination)) return (int)Status.AlreadyExists;
            FileFormat.GetFileNameStripExtensions(path, out var sourceExtension);
            FileFormat.GetFileNameStripExtensions(destination, out var outputExtension);
            if (!string.Equals(sourceExtension, outputExtension, StringComparison.OrdinalIgnoreCase)) return (int)Status.UnsupportedOutputFormat;
            var parent = Path.GetDirectoryName(destination) ?? throw new DirectoryNotFoundException();
            if (!Directory.Exists(parent)) throw new DirectoryNotFoundException(parent);
            var sourceDirectory = Directory.CreateTempSubdirectory("slicer-uvtools-");
            try
            {
                var copy = Path.Combine(sourceDirectory.FullName, Path.GetFileName(path));
                File.Copy(path, copy);
                using var archive = FileFormat.Open(copy, FileFormat.FileDecodeType.Full);
                if (archive is null) return UnrecognizedStatus(copy);
                *before = archive.LayerCount;
                *heightBefore = archive.PrintHeight;
                *secondsBefore = archive.PrintTime;
                var originalLayers = archive.Layers.ToArray();
                var repair = new OperationRepairLayers(archive)
                {
                    RepairIslands = false,
                    RepairResinTraps = false,
                    RepairSuctionCups = false,
                    RemoveEmptyLayers = true,
                };
                if (!repair.Execute()) throw new InvalidOperationException("UVTools repair did not complete");
                *after = archive.LayerCount;
                var remaining = new HashSet<UVtools.Core.Layers.Layer>(archive.Layers, ReferenceEqualityComparer.Instance);
                var indices = originalLayers.Select((layer, index) => (layer, index))
                    .Where(item => !remaining.Contains(item.layer)).Select(item => (uint)item.index).ToArray();
                if (indices.Length != *before - *after) throw new InvalidDataException("Could not identify removed layers");
                *removedCount = (uint)indices.Length;
                if (indices.Length > 0)
                {
                    *removed = (uint*)Marshal.AllocHGlobal(checked(indices.Length * sizeof(uint)));
                    for (int index = 0; index < indices.Length; index++) (*removed)[index] = indices[index];
                }
                var outputDirectory = Path.Combine(parent, ".slicer-uvtools-" + Guid.NewGuid().ToString("N"));
                Directory.CreateDirectory(outputDirectory);
                try
                {
                    var staged = Path.Combine(outputDirectory, Path.GetFileName(destination));
                    archive.SaveAs(staged);
                    using (var check = FileFormat.Open(staged, FileFormat.FileDecodeType.Full))
                    {
                        if (check is null || check.LayerCount != *after) throw new InvalidDataException("Repaired archive has an unexpected layer count");
                        *heightAfter = check.PrintHeight;
                        *secondsAfter = check.PrintTime;
                    }
                    File.Move(staged, destination, false);
                    published = true;
                    return (int)Status.Success;
                }
                finally { Directory.Delete(outputDirectory, true); }
            }
            finally { sourceDirectory.Delete(true); }
        }
        catch (IOException) when (destination is not null && Path.Exists(destination)) { return (int)Status.AlreadyExists; }
        catch (Exception exception) { return ErrorStatus(exception, error); }
        finally
        {
            if (!published && removed is not null && *removed is not null)
            {
                Marshal.FreeHGlobal((nint)(*removed));
                *removed = null;
            }
        }
    }

    [UnmanagedCallersOnly(EntryPoint = "uv_diagnostics")]
    public static unsafe int Diagnostics(byte* file, byte** output, int* length, byte** error)
    {
        lock (Sync) return ReadDiagnostics(file, output, length, error);
    }

    static unsafe int ReadDiagnostics(byte* file, byte** output, int* length, byte** error)
    {
        if (error is not null) *error = null;
        try
        {
            var path = Marshal.PtrToStringUTF8((nint)file);
            if (path is null || output is null || length is null || error is null) return (int)Status.InvalidArgument;
            *output = null;
            *length = 0;
            var directory = Directory.CreateTempSubdirectory("slicer-uvtools-");
            try
            {
                var copy = Path.Combine(directory.FullName, Path.GetFileName(path));
                File.Copy(path, copy);
                using var archive = FileFormat.Open(copy, FileFormat.FileDecodeType.Full);
                if (archive is null) return UnrecognizedStatus(copy);
                var issues = archive.IssueManager.DetectIssues();
                using var stream = new MemoryStream();
                using (var writer = new BinaryWriter(stream, Encoding.UTF8, true))
                {
                    writer.Write(archive.MachineZ > 0);
                    writer.Write(issues.Count);
                    foreach (var issue in issues)
                    {
                        writer.Write((int)issue.Type);
                        writer.Write(issue.StartLayerIndex);
                        writer.Write(issue.EndLayerIndex);
                        writer.Write(issue.BoundingRectangle.X);
                        writer.Write(issue.BoundingRectangle.Y);
                        writer.Write(issue.BoundingRectangle.Width);
                        writer.Write(issue.BoundingRectangle.Height);
                        writer.Write(issue.PixelCount);
                    }
                }
                var data = stream.ToArray();
                *output = (byte*)Marshal.AllocHGlobal(data.Length);
                Marshal.Copy(data, 0, (nint)(*output), data.Length);
                *length = data.Length;
                return (int)Status.Success;
            }
            finally { directory.Delete(true); }
        }
        catch (Exception exception)
        {
            if (output is not null && *output is not null)
            {
                Marshal.FreeHGlobal((nint)(*output));
                *output = null;
            }
            return ErrorStatus(exception, error);
        }
    }

    [UnmanagedCallersOnly(EntryPoint = "uv_thumbnails")]
    public static unsafe int Thumbnails(byte* file, byte** output, int* length, byte** error)
    {
        lock (Sync) return ReadThumbnails(file, output, length, error);
    }

    static unsafe int ReadThumbnails(byte* file, byte** output, int* length, byte** error)
    {
        if (error is not null) *error = null;
        try
        {
            var path = Marshal.PtrToStringUTF8((nint)file);
            if (path is null || output is null || length is null || error is null) return (int)Status.InvalidArgument;
            *output = null;
            *length = 0;
            var directory = Directory.CreateTempSubdirectory("slicer-uvtools-");
            try
            {
                var copy = Path.Combine(directory.FullName, Path.GetFileName(path));
                File.Copy(path, copy);
                using var archive = FileFormat.Open(copy, FileFormat.FileDecodeType.Partial);
                if (archive is null) return UnrecognizedStatus(copy);
                using var stream = new MemoryStream();
                using (var writer = new BinaryWriter(stream, Encoding.UTF8, true))
                {
                    writer.Write(archive.ThumbnailsCount);
                    foreach (var image in archive.Thumbnails)
                    {
                        var png = FileFormat.EncodeImage(FileFormat.DATATYPE_PNG, image);
                        writer.Write(image.Width);
                        writer.Write(image.Height);
                        writer.Write(png.Length);
                        writer.Write(png);
                    }
                }
                var data = stream.ToArray();
                *output = (byte*)Marshal.AllocHGlobal(data.Length);
                Marshal.Copy(data, 0, (nint)(*output), data.Length);
                *length = data.Length;
                return (int)Status.Success;
            }
            finally { directory.Delete(true); }
        }
        catch (Exception exception)
        {
            if (output is not null && *output is not null)
            {
                Marshal.FreeHGlobal((nint)(*output));
                *output = null;
            }
            return ErrorStatus(exception, error);
        }
    }

    [UnmanagedCallersOnly(EntryPoint = "uv_preview_layers")]
    public static unsafe int PreviewLayers(byte* file, uint first, uint end, byte** output, int* length, byte** error)
    {
        lock (Sync) return ReadLayers(file, first, end, output, length, error);
    }

    static unsafe int ReadLayers(byte* file, uint first, uint end, byte** output, int* length, byte** error)
    {
        if (error is not null) *error = null;
        try
        {
            var path = Marshal.PtrToStringUTF8((nint)file);
            if (path is null || output is null || length is null || error is null || first > end) return (int)Status.InvalidArgument;
            *output = null;
            *length = 0;
            var directory = Directory.CreateTempSubdirectory("slicer-uvtools-");
            try
            {
                var copy = Path.Combine(directory.FullName, Path.GetFileName(path));
                File.Copy(path, copy);
                var format = FileFormat.FindByExtensionOrFilePath(copy);
                var partialDecode = first == end || format is ChituboxFile or SL1File;
                using var archive = FileFormat.Open(copy, partialDecode ? FileFormat.FileDecodeType.Partial : FileFormat.FileDecodeType.Full);
                if (archive is null) return UnrecognizedStatus(copy);
                if (end > archive.LayerCount) return (int)Status.LayerOutOfRange;
                if (first == end) return (int)Status.Success;
                using var input = archive is ChituboxFile ? File.OpenRead(copy) : null;
                using var zip = archive is SL1File ? ZipFile.OpenRead(copy) : null;
                var entries = new Dictionary<uint, ZipArchiveEntry>();
                if (zip is not null)
                    foreach (var entry in zip.Entries)
                    {
                        var match = Regex.Match(entry.Name, @"([0-9]{5})[.]png$");
                        if (match.Success && uint.TryParse(match.Groups[1].Value, out uint index) && index >= first && index < end)
                            entries[index] = entry;
                    }
                using var stream = new MemoryStream();
                using (var writer = new BinaryWriter(stream, System.Text.Encoding.UTF8, true))
                {
                    for (uint index = first; index < end; index++)
                    {
                        using var image = archive is ChituboxFile ctb
                            ? DecodeChituboxLayer(ctb, input!, index)
                            : archive is SL1File
                            ? DecodeSl1Layer(archive, entries, index)
                            : archive.Layers[index].LayerMat;
                        var png = FileFormat.EncodeImage(FileFormat.DATATYPE_PNG, image);
                        writer.Write(png.Length);
                        writer.Write(png);
                    }
                }
                var data = stream.ToArray();
                if (data.Length == 0) return (int)Status.Success;
                *output = (byte*)Marshal.AllocHGlobal(data.Length);
                Marshal.Copy(data, 0, (nint)(*output), data.Length);
                *length = data.Length;
                return (int)Status.Success;
            }
            finally { directory.Delete(true); }
        }
        catch (Exception exception)
        {
            if (output is not null && *output is not null)
            {
                Marshal.FreeHGlobal((nint)(*output));
                *output = null;
            }
            return ErrorStatus(exception, error);
        }
    }

    static Mat DecodeSl1Layer(FileFormat archive, Dictionary<uint, ZipArchiveEntry> entries, uint index)
    {
        if (!entries.TryGetValue(index, out var entry)) throw new InvalidDataException($"Layer {index} not found");
        if (entry.Length > int.MaxValue) throw new InvalidDataException("Layer image is too large");
        using var input = entry.Open();
        using var data = new MemoryStream();
        input.CopyTo(data);
        var image = new Mat();
        try
        {
            CvInvoke.Imdecode(data.ToArray(), ImreadModes.Grayscale, image);
            if (image.IsEmpty || image.Width != archive.ResolutionX || image.Height != archive.ResolutionY)
                throw new InvalidDataException("Invalid SL1 layer image");
            return image;
        }
        catch (Emgu.CV.Util.CvException error)
        {
            image.Dispose();
            throw new InvalidDataException("Invalid SL1 layer image", error);
        }
        catch { image.Dispose(); throw; }
    }

    static Mat DecodeChituboxLayer(ChituboxFile archive, FileStream input, uint index)
    {
        var definitions = archive.LayerDefinitions ?? throw new InvalidDataException("Missing layer definitions");
        for (int plane = 0; plane < definitions.GetLength(0); plane++)
        {
            var layer = definitions[plane, index];
            ulong offset = (ulong)layer.PageNumber * (ulong)ChituboxFile.PageSize + layer.DataAddress;
            ulong fileLength = (ulong)input.Length;
            if (layer.DataSize > int.MaxValue || offset > fileLength || layer.DataSize > fileLength - offset)
                throw new InvalidDataException("Layer data exceeds archive bounds");
            layer.EncodedRle = new byte[(int)layer.DataSize];
            input.Position = (long)offset;
            input.ReadExactly(layer.EncodedRle);
        }
        return definitions[0, index].Decode(index);
    }

    [UnmanagedCallersOnly(EntryPoint = "uv_free")]
    public static unsafe void Free(byte* data) => Marshal.FreeHGlobal((nint)data);
}
