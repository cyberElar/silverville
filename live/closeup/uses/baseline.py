"""Reviewed inputs. Never auto-update these values from a failing build."""

# WARNING: the first four files have line-based selectors in civic.mjs and replay.py.
# Review selectors BEFORE changing fingerprints. Source hashes use LF, assets use raw decompressed bytes.
SOURCES = {
    "src/civic.js": (565, "fc5b280a7f507c0a23af1105291ce87f71795449521595d0e8e3d6339348aeaa"),
    "src/energy.js": (176, "11af8cd0b6d37a00aaa04f9527d577db6b0adbb085ab267aa3d6c5dbb9cbdd2f"),
    "live/railway.py": (389, "d6e6ef43ff1e8a4fdcc27269398f2748389817502765f6ee7ae627e1a9925cf9"),
    "live/promenade.py": (379, "a9ba46e5d0af6cff21a1319e987295aa98bb9dfcbb8b9c87e1791615f965656f"),
    "src/blocks.js": (91, "1d8740e93840aff3c140a5fc359a789536b398e10141f66099dea422b8b867c6"),
    "src/data.js": (48, "074ea549d6a2b5be35af3af698840cb93ff7af873521aa7a33bafbf0d9083513"),
    "blender/transfer.mjs": (52, "c4fb0ed3b98506d6fcd5d72761f0cd28c7065845bd07b50ae45443ec0ab13a82"),
    "blender/scene.py": (221, "09b2356cd7c209531c21deab3877d7842b0ac9c0abb2c163d7752763a0560fd0"),
    "blender/urban_utils.py": (57, "3b9271622f245705cc37854f37151f5c0187bdfbb648cf88568f67149702129c"),
    "live/streetscape.py": (213, "7f700230216fe209556e59e8ad28a38283d3ebd8a00c469b4b9cc440819da6d9"),
    "live/plan.py": (331, "6c60e0dd2b329ff0e281d78d6f5182e66dc3d14322d717888081cb9e4b456ce2"),
    "live/city.py": (335, "6f29dc5df3a25f5f741cea14421771cde553bfcc20a48f32f19457b190bdd525"),
    "live/surfaces.py": (430, "b9d3c2f7f6cd8d5d50180799c26236b7513a23b11d2dcfbadb653ff07675a068"),
    "live/quayside.py": (578, "15869d3c95a70de062316dacd43e4c0768f4cebc589fba54cecd8e1a9c7743fb"),
    "live/street_export.py": (178, "6b03ce9c559c757ed5adfb095bf12d037f6617e077a59af0bb5d1c9a72464582"),
    "live/facades.py": (289, "a049a7e21a53ca3c594ebb486961afd7783d7b9d4637e588becbf2bc9105e616"),
    "live/neighborhood.py": (307, "dc23fd3a79bbe10ce91a199792a633a0ca3f7dac9a5c79c87e1dbcc504ade499"),
}

ASSETS = {
    "district": "2ba2b3ddf6ffb5ea58b08e6318a58ee35880af1b81346e4199226c73ccec510c",
    "surfaces": "c978b4346b1df3d21e0d3ca59d08bb899a77a336f748f7a230489e58e4afa915",
    "routes": "501a375299846da49938dfbf3fe12ae539a07872f8208ae7fb4ebe9e03743772",
    "dynamic": "4efe4240be8e34ce006a12b561e22c4a154570a7b157a3b994398bc5aebf2268",
}

OUTPUT = "47269d9e310aea242db0ad6e0e6773381c96bb7b11df1db67251eb7d48d88106"
