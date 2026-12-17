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
    "live/plan.py": (473, "b4ad294b032a294f519b3bce4f85956de225f811a7d3e6a1870a9b60bdfed776"),
    "live/riverfront/approaches/layout.json": (1, "853e965b3e14c89d36b2665dd4a428708e2b0e49833e6d34dd649d59f4ab98f1"),
    "live/riverfront/sites.json": (89, "2fd787c23106cb2cf01b46fa3ecbdaac6f583951af60b05d2143ae7723544694"),
    "live/riverfront/nuclear.py": (157, "33d2da006d525fcdfdd4b7ee9fd2f8ae4cdc29cad474da039cc6813c4823c1d3"),
    "live/riverfront/frontages.json": (423, "c1486602570cab636781b45e6e3354e47a7d8d50ebb7fd863b1b4168d14c54de"),
    "live/riverfront/addresses.json": (308, "c67cb5d68d82012e82b03c6b28b9e7ea1f5a918a23edfe73c8e6319a380b6559"),
    "live/city.py": (347, "381dfa9a74db0f643d0e606c7f3bf8d4ef7f03c35e39c03a7c21aa4acdceab8e"),
    "live/ground.py": (181, "d6c8df42bdd240a42387d01c843971c814603955065b5cb3ff880125db2ce9ff"),
    "live/riparian.py": (127, "b0b171c5e4be993e5199f6270694b8c6ded21e4c21674fe4e7e14bb54c722298"),
    "blender/banks.py": (195, "26324fd6517f0e3bc36e9030956ba81656f7199066ef806619748ca16cfd2caa"),
    "live/mobility.py": (289, "0c03d94f3adeec8436fad61326557c6390576f9af67b6de317b6c9d263101013"),
    "live/riverfront/quay_timing.py": (88, "b18fe210653651f0a4894fa8f9a189295d44afd2f871a33a11943f11fc44ce85"),
    "live/surfaces.py": (430, "b9d3c2f7f6cd8d5d50180799c26236b7513a23b11d2dcfbadb653ff07675a068"),
    "live/quayside.py": (578, "15869d3c95a70de062316dacd43e4c0768f4cebc589fba54cecd8e1a9c7743fb"),
    "live/street_export.py": (178, "6b03ce9c559c757ed5adfb095bf12d037f6617e077a59af0bb5d1c9a72464582"),
    "live/facades.py": (289, "a049a7e21a53ca3c594ebb486961afd7783d7b9d4637e588becbf2bc9105e616"),
    "live/neighborhood.py": (307, "dc23fd3a79bbe10ce91a199792a633a0ca3f7dac9a5c79c87e1dbcc504ade499"),
    "live/riverfront/noise.py": (369, "9c456cbcb384033e8821014eb6327a8edfef4c04fabc825a61995f7331c59047"),
    "live/crossings.py": (528, "93781765dbe27918883743a5bda2648fd643b7b1e6b302b8130832100ea76341"),
    "live/detail/sites/northbridge.py": (314, "7b4d947d98f7e47bc7f8cf4593010fab31ebe152af87881798d91b5f45933003"),
    "live/riverfront/approaches/__init__.py": (102, "afb08d91e231637065471c3155fe61bb36c5026c29aa1e1792f170b6fe48777a"),
    "live/riverfront/approaches/model.py": (288, "83a43be41557bc481286a70104c4af2aec9430dc56bb37072a1a75f5dac0b1fe"),
    "live/riverfront/approaches/signs.py": (96, "2e23c2a31535249705a31b986f521d2d63ff637d897c627657ac32f87c40edc7"),
    "live/riverfront/approaches/mouths.py": (22, "cdc3aa691dc9b593311db5084d2ccfae657481aa038babc12fa8edadc46a3e80"),
}

ASSETS = {
    "district": "c11406a253a59a71b4788d1737d845cd738c48ad896bc63294e27abb9595d903",
    "surfaces": "68df756bd3310631bbfa11805fc153aaef796cea769a2c2c01f4445a4935d402",
    "routes": "a73d82e69196224288f3f8353bf01b0d3b1e4d693d06287652dc9a38a2da9355",
    "dynamic": "4efe4240be8e34ce006a12b561e22c4a154570a7b157a3b994398bc5aebf2268",
}

OUTPUT = "2eba5b29b9357ed325fae049841830cf244f94e7dc5807b76ed3c926ec378219"

# Ordered triangle positions in mm. Glass and opaque faces share the screen name.
PROTECTED = {
    "Silverville | Silver Creek crossings.001/opaque": [
        75096,
        "3b9fa92fd7d47065ad7d8a41c3a6c49c0b1b381ee06f1805a37d4b56710826b5"
    ],
    "Silverville | Silver Creek crossings/opaque": [
        134744,
        "39d91edbefae38c9c1bef929e103abda89f6e83473a3fd81cb202b5fe6f48c36"
    ],
    "Trackside | Noise screens/glass": [
        420,
        "8f0bb37da060fe2297ee520e48ff1cdd33ad5eaf7de74ef18a4a20321092cb80"
    ],
    "Trackside | Noise screens/opaque": [
        22896,
        "b11d9d05cf1bf19cb0d4a379813fe06fd231caaed2ff9b9bfe21c5323734ab01"
    ]
}
