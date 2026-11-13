using System;
using System.Runtime.InteropServices;
using System.IO;
using UVtools.Core.FileFormats;

public static class Probe
{
    [UnmanagedCallersOnly(EntryPoint = "uv_open_metadata")]
    public static unsafe int OpenMetadata(byte* file, int full, uint* layers, float* seconds,
        float* ml, int* hasVolume, float* volumeMl)
    {
        try
        {
            var path = Marshal.PtrToStringUTF8((nint)file);
            if (path is null || layers is null || seconds is null || ml is null || hasVolume is null || volumeMl is null) return 1;
            var directory = Directory.CreateTempSubdirectory("slicer-uvtools-");
            try
            {
                var copy = Path.Combine(directory.FullName, Path.GetFileName(path));
                File.Copy(path, copy);
                using var archive = FileFormat.Open(copy, full != 0 ? FileFormat.FileDecodeType.Full : FileFormat.FileDecodeType.Partial);
                if (archive is null) return 2;
                *layers = archive.LayerCount;
                *seconds = archive.PrintTime;
                *ml = archive.MaterialMilliliters;
                *hasVolume = full != 0 && archive.DisplayWidth > 0 && archive.DisplayHeight > 0 &&
                    archive.ResolutionX > 0 && archive.ResolutionY > 0 && archive.LayerHeight > 0 ? 1 : 0;
                *volumeMl = *hasVolume != 0 ? archive.Volume / 1000f : 0;
                return 0;
            }
            finally { directory.Delete(true); }
        }
        catch (Exception error) { Console.Error.WriteLine(error); return 3; }
    }

    [UnmanagedCallersOnly(EntryPoint = "uv_preview_layers")]
    public static unsafe int PreviewLayers(byte* file, uint first, uint end, byte** output, int* length)
    {
        try
        {
            var path = Marshal.PtrToStringUTF8((nint)file);
            if (path is null || output is null || length is null || first > end) return 1;
            *output = null;
            *length = 0;
            var directory = Directory.CreateTempSubdirectory("slicer-uvtools-");
            try
            {
                var copy = Path.Combine(directory.FullName, Path.GetFileName(path));
                File.Copy(path, copy);
                using var archive = FileFormat.Open(copy, FileFormat.FileDecodeType.Full);
                if (archive is null) return 2;
                if (end > archive.LayerCount) return 4;
                using var stream = new MemoryStream();
                using (var writer = new BinaryWriter(stream, System.Text.Encoding.UTF8, true))
                {
                    for (uint index = first; index < end; index++)
                    {
                        using var image = archive.Layers[index].LayerMat;
                        var png = FileFormat.EncodeImage(FileFormat.DATATYPE_PNG, image);
                        writer.Write(png.Length);
                        writer.Write(png);
                    }
                }
                var data = stream.ToArray();
                if (data.Length == 0) return 0;
                *output = (byte*)Marshal.AllocHGlobal(data.Length);
                Marshal.Copy(data, 0, (nint)(*output), data.Length);
                *length = data.Length;
                return 0;
            }
            finally { directory.Delete(true); }
        }
        catch (Exception error)
        {
            if (output is not null && *output is not null)
            {
                Marshal.FreeHGlobal((nint)(*output));
                *output = null;
            }
            Console.Error.WriteLine(error);
            return 3;
        }
    }

    [UnmanagedCallersOnly(EntryPoint = "uv_free")]
    public static unsafe void Free(byte* data) => Marshal.FreeHGlobal((nint)data);
}
