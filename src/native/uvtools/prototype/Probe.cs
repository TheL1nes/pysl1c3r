using System;
using System.Runtime.InteropServices;
using System.IO;
using System.Text;
using Emgu.CV;
using UVtools.Core.FileFormats;

public static class Probe
{
    public enum Status { Success, InvalidArgument, UnsupportedFormat, Failure, LayerOutOfRange, NotFound, InvalidArchive }
    static readonly object Sync = new();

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
            InvalidDataException or FileLoadException => (int)Status.InvalidArchive,
            _ => (int)Status.Failure,
        };
    }

    [UnmanagedCallersOnly(EntryPoint = "uv_open_metadata")]
    public static unsafe int OpenMetadata(byte* file, int full, uint* layers, float* seconds,
        float* ml, int* hasVolume, float* volumeMl, float* recalculatedMl, byte** error)
    {
        lock (Sync) return ReadMetadata(file, full, layers, seconds, ml, hasVolume, volumeMl, recalculatedMl, error);
    }

    static unsafe int ReadMetadata(byte* file, int full, uint* layers, float* seconds,
        float* ml, int* hasVolume, float* volumeMl, float* recalculatedMl, byte** error)
    {
        if (error is not null) *error = null;
        try
        {
            var path = Marshal.PtrToStringUTF8((nint)file);
            if (path is null || layers is null || seconds is null || ml is null || hasVolume is null || volumeMl is null || recalculatedMl is null || error is null) return (int)Status.InvalidArgument;
            var directory = Directory.CreateTempSubdirectory("slicer-uvtools-");
            try
            {
                var copy = Path.Combine(directory.FullName, Path.GetFileName(path));
                File.Copy(path, copy);
                using var archive = FileFormat.Open(copy, full != 0 ? FileFormat.FileDecodeType.Full : FileFormat.FileDecodeType.Partial);
                if (archive is null) return (int)Status.UnsupportedFormat;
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
                var partialDecode = first == end || FileFormat.FindByExtensionOrFilePath(copy) is ChituboxFile;
                using var archive = FileFormat.Open(copy, partialDecode ? FileFormat.FileDecodeType.Partial : FileFormat.FileDecodeType.Full);
                if (archive is null) return (int)Status.UnsupportedFormat;
                if (end > archive.LayerCount) return (int)Status.LayerOutOfRange;
                if (first == end) return (int)Status.Success;
                using var input = archive is ChituboxFile ? File.OpenRead(copy) : null;
                using var stream = new MemoryStream();
                using (var writer = new BinaryWriter(stream, System.Text.Encoding.UTF8, true))
                {
                    for (uint index = first; index < end; index++)
                    {
                        using var image = archive is ChituboxFile ctb
                            ? DecodeChituboxLayer(ctb, input!, index)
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
