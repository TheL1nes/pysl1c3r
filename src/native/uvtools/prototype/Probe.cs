using System;
using System.Runtime.InteropServices;
using UVtools.Core.FileFormats;

public static class Probe
{
    [UnmanagedCallersOnly(EntryPoint = "uv_open_metadata")]
    public static unsafe int OpenMetadata(byte* file, uint* layers, float* seconds, float* ml)
    {
        try
        {
            var path = Marshal.PtrToStringUTF8((nint)file);
            if (path is null || layers is null || seconds is null || ml is null) return 1;
            using var archive = FileFormat.Open(path, FileFormat.FileDecodeType.Partial);
            if (archive is null) return 2;
            *layers = archive.LayerCount;
            *seconds = archive.PrintTime;
            *ml = archive.MaterialMilliliters;
            return 0;
        }
        catch (Exception error) { Console.Error.WriteLine(error); return 3; }
    }
}
