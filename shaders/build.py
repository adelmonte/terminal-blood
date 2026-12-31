#!/usr/bin/env python3
"""Compiles the shaders here with glslc and writes them, as SPIR-V words, to src/shaders.blood."""
import os, struct, subprocess, tempfile

here = os.path.dirname(os.path.abspath(__file__))
names = [("quad.vert", "QUAD_VERTEX"), ("quad.frag", "QUAD_FRAGMENT"), ("trail.vert", "TRAIL_VERTEX"), ("trail.frag", "TRAIL_FRAGMENT")]
out = "/// The shaders in `shaders/`, compiled to SPIR-V by `shaders/build.py`. Not written by hand.\nnamespace terminal\n"
for file, name in names:
    with tempfile.NamedTemporaryFile(suffix=".spv") as spv:
        subprocess.run(["glslc", "-O", os.path.join(here, file), "-o", spv.name], check=True)
        data = open(spv.name, "rb").read()
    words = struct.unpack("<%dI" % (len(data) // 4), data)
    out += "\npub const %s: [u32; %d] = [\n" % (name, len(words))
    for i in range(0, len(words), 8):
        out += "    " + ", ".join("0x%08x" % w for w in words[i:i + 8]) + ",\n"
    out += "]\n"
open(os.path.join(here, "..", "src", "shaders.blood"), "w").write(out)
