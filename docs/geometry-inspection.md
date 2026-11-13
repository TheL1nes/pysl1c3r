# Geometry inspection

`DragonfruitSlicer.inspect_geometry(path)` inspects binary STL and raw triangle-position BIN files without slicing or changing the input. It reports counts and typed findings for degenerate triangles, boundary edges, edges shared by more than two triangles, inconsistently wound adjacent triangles and disconnected components. Components are connected through shared edges; vertices are compared exactly, with positive and negative zero treated as equal. Degenerate triangles are counted but excluded from the edge and component checks.

A closed and consistently wound mesh is not necessarily printable. Outward orientation and self-intersections are explicitly listed as skipped checks. The inspection does not repair the file, apply printing settings, detect all printability issues or support other model formats. Missing, unreadable, empty, truncated and non-finite inputs produce errors.
