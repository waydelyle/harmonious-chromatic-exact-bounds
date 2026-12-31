#!/usr/bin/env python3
"""
Shared strict I/O, path validation, JSON parsing, metadata validation,
PNG structural validation, and repository integrity helpers for the
harmonious chromatic number verification suite.
"""
import sys

sys.dont_write_bytecode = True

import hashlib
import io
import json
import math
import os
import re
import stat
import struct
import zlib
from pathlib import Path
from typing import Any

MAX_PNG_BYTES = 2 * 1024 * 1024  # 2 MiB upper bound (shipped PNGs are ~688 KB and ~756 KB)
MAX_TEXT_FILE_BYTES = 64 * 1024 * 1024
MAX_REPO_FILE_BYTES = 256 * 1024 * 1024

FORBIDDEN_LINE_SEPS = frozenset({
    "\x0b",
    "\x0c",
    "\x1c",
    "\x1d",
    "\x1e",
    "\x85",
    "\u2028",
    "\u2029",
})

HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
HEX2_RE = re.compile(r"^[0-9a-f]{2}$")
HEX38_RE = re.compile(r"^[0-9a-f]{38}$")
PACK_FILE_RE = re.compile(r"^pack-[0-9a-f]{40}\.(pack|idx|rev|bitmap|mtimes)$")
GRAPH_FILE_RE = re.compile(r"^graph-[0-9a-f]{40}\.graph$")
ORCID_RE = re.compile(r"^[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]$")
STRICT_INT_RE = re.compile(r"^[+-]?[0-9]+$")

ALLOWED_GIT_TOP_DIRS = frozenset({
    "branches",
    "hooks",
    "info",
    "logs",
    "objects",
    "refs",
    "rr-cache",
})

ALLOWED_GIT_TOP_FILES = frozenset({
    "COMMIT_EDITMSG",
    "FETCH_HEAD",
    "HEAD",
    "MERGE_HEAD",
    "MERGE_MODE",
    "MERGE_MSG",
    "ORIG_HEAD",
    "config",
    "description",
    "index",
    "packed-refs",
    "shallow",
})

ALLOWED_GIT_OBJECTS_INFO_FILES = frozenset({
    "packs",
    "alternates",
    "http-alternates",
    "commit-graph",
})

ALLOWED_GIT_OBJECTS_INFO_DIRS = frozenset({
    "commit-graphs",
})

ALLOWED_GIT_INFO_FILES = frozenset({
    "exclude",
    "attributes",
    "refs",
    "grafts",
})

MACOS_LEADING_SYMLINKS = frozenset({"tmp", "var", "etc"})

ZENODO_TOP_KEYS = frozenset({
    "title",
    "upload_type",
    "description",
    "creators",
    "license",
    "keywords",
    "related_identifiers",
})

ZENODO_CREATOR_KEYS = frozenset({"name", "affiliation", "orcid"})
ZENODO_RELATED_KEYS = frozenset({"identifier", "relation", "scheme"})
ZENODO_ALLOWED_RELATIONS = frozenset({
    "references",
    "cites",
    "isSupplementTo",
    "isDerivedFrom",
    "isVersionOf",
})
ZENODO_ALLOWED_SCHEMES = frozenset({"doi", "arxiv", "url", "handle", "isbn", "issn"})

EXPECTED_CREATOR_NAME = "Lyle, Wayde"
EXPECTED_CREATOR_ORCID = "0009-0002-3379-4540"

MUTABLE_SCRIPT_FILES = frozenset({
    "figures/generate_figures.py",
    "verifier/release_io.py",
    "verifier/verify_all.py",
    "verifier/verify_harmonious.py",
    "verifier/verify_johnson_mis.py",
})

CANONICAL_FIGURE_META: dict[str, dict[str, Any]] = {
    "figures/fig1_dimacs_harmonious_bounds.png": {
        "filename": "fig1_dimacs_harmonious_bounds.png",
        "size": (2887, 1650),
        "mode": "RGBA",
        "pixel_sha256": "1b5730a624869f5102d280a963f21a3570b709c75a41e6d8d3cfb3d4af658019",
        "shipped_sha256": "9fcaba230b41f06929b14fca95b6dba3967bec93338d30c799a443122d1e4962",
    },
    "figures/fig2_structured_families_hypercubes_cages.png": {
        "filename": "fig2_structured_families_hypercubes_cages.png",
        "size": (3000, 1556),
        "mode": "RGBA",
        "pixel_sha256": "49a10aa03ec7153441f6542949defc1e1332b5956888b57982cfd35a80f24ae6",
        "shipped_sha256": "bedea3f59ea06d2afbffb240c585a0cc253d013f2c9e3991ce65f69166f1f2c2",
    },
}

# Pinned SHA-256 digests for all 111 immutable release files (v1.0.0 data,
# witnesses, cliques, CNF/DRAT proofs, C++ sources, figures, docs, metadata).
IMMUTABLE_RELEASE_SHA256: dict[str, str] = {
    ".gitignore": "45f2487b684d13a5d0b8c48d56cb128866e8a46b83ca4e992bb9444dbe8606be",
    ".zenodo.json": "459720a1e782f7f234104dc474cb6cadadbca68a16b6fd5c29bd2ad084353354",
    "LICENSE": "87139eeaa93ec7b45b301588027b7eac36bbdf2a43389ce15e93724649624c5b",
    "README.md": "c6de9ed7398e601b37075ec2d3c4678d0096accdabc66f9c36bdaf6c3051a08d",
    "certificates/cliques/C5x5.clq": "3882aaa312c1adfd1d8ee2adb043f7da749f67e06fea47d11ea341e7ffd73264",
    "certificates/cliques/C6x6.clq": "e4d9d57d407b8119362f973668bf740e0a19ad806b9c1b2361c6e67249dc9a35",
    "certificates/cliques/J6_3.clq": "90a94f848535d1d4e16dbc1a0aae928b04caec01e4c2f21dea9ec9d942599f20",
    "certificates/cliques/J7_3.clq": "ecc877c9238d932634015ab7ff096cc0fd43b984de4d5cfe28c4676a95c8fadd",
    "certificates/cliques/K7_3.clq": "760d6833356fb148b126da65443f54cd3d3b1d2926c3a922b2910dbcd99feced",
    "certificates/cliques/P4x4.clq": "e60ef5d069b344b3e0862c520ddaab231a58fc893e5432846e98f9df35aa2069",
    "certificates/cliques/P5x5.clq": "7294a047479de21050ca6e7952378c6b541c6e7f297bee8d382328c257a2cc49",
    "certificates/cliques/P6x6.clq": "b312e8be95b65c11573a4b6cba188d022035336e19105d53ccb41245d7986ad8",
    "certificates/cliques/Q4.clq": "5ec576edf85a0e78a9ce733d6c4f5055f018d0fe3cf28be974fe2b4991639e66",
    "certificates/cliques/Q5.clq": "34534c25f06df3ee2aaa4c90a85f4b04f1138d9668a165c06f324d830650980f",
    "certificates/cliques/Q6.clq": "09644e96b2246689f0b7e5b24ca8efcad291062f2dbc8988de8852db99646afe",
    "certificates/cliques/Q7.clq": "3f41805661067351457f338a279abc2f5a1eca5d5c8985f236649644b8d0b956",
    "certificates/cliques/anna.clq": "6dd0b416873f459679fd182b193cad1f1a3f810709ca3365a8f65350b22fe003",
    "certificates/cliques/balaban10.clq": "bd62af59a670cf7cd6993bf1d1ae71ef74f7f7baff3bfdb35312824ad6fcf6e2",
    "certificates/cliques/games120.clq": "2c786ef4014e51a68401873018bce10b963c8c16b0eb002bc499be2e0230167e",
    "certificates/cliques/gq3_3.clq": "ddfcc8fd489f072346f8e41c7e287cfd4604eee88d148db6b2fc34cedf2fc298",
    "certificates/cliques/mcgee.clq": "90d1f0ab81713ce2ba808664339b913d6ba1083527a49565209b9562244cc370",
    "certificates/cliques/miles1000.clq": "7ade52b65684e60ed0f04a8e0d6772fa4c4d997af879662c94a0ef6a994c699f",
    "certificates/cliques/miles1500.clq": "ba46233e076dbb4b7ff79277281babff3b0c8899d3e48bf6158505297918c972",
    "certificates/cliques/miles250.clq": "3b914902583d30a95ed0f8f5f5f03f9b7c7bd1bdeab30e66893af18fbdda52a8",
    "certificates/cliques/miles500.clq": "458f93418b22b63fbced632458f827de8b4239372468ad0d594665904f42444e",
    "certificates/cliques/miles750.clq": "46d3e076b109aba8173787c353606c4b884935cbe64e6468a052a6676115565e",
    "certificates/cliques/mulsol.i.1.clq": "291c86bd82a70934f1a4cc0a3dbfd3c90463767a46d6da35e44c9cd0ec7566a2",
    "certificates/cliques/mulsol.i.2.clq": "285266c3adeafc48379f5a82e8f3a2fad93233bd3ebe65373a60c88136d33160",
    "certificates/cliques/mulsol.i.3.clq": "a5b79491b1dde98a834a5db81474b20935dbbbf3a36f08a6e2c8c028cfbf3398",
    "certificates/cliques/mulsol.i.4.clq": "ab861da81c970fcc9904e803691cf6edfb67aa1d3d87b706e9c26b28c7cd6e57",
    "certificates/cliques/mulsol.i.5.clq": "7d43724248bfd8390c28cbd7a0241ff0d01467e94eff36ce58c6798ce0a536a5",
    "certificates/drat/J6_3_k18.drat": "c27d29f2454149d4af207d48a19e07c0e8a72329edd6732ace7fe0d2db23fadc",
    "certificates/drat/J_6_3__k18.cnf": "d44b3ba8bcb02c486d9abe060c39bcf1e691dda69e291cf03ec29a236da863fd",
    "certificates/drat/Q4_k11.drat": "2031f88e50ec806b16f23349fec7478a701c936535ce283188151d5730b25d63",
    "certificates/drat/Q_4_k11.cnf": "17540484c23fca1df13514f53311fbd47a79cba8004c869a24a4bb7af47f9ba2",
    "certificates/drat/miles1000.col_k97.cnf.gz": "d85b6e9f16a7a8f0f90ee77aec4a437154c2e02bb03fb290a3da5c37ddaacc87",
    "certificates/drat/miles1000_k97.drat.gz": "376799ff6941d6e0812ae1dad595cd067ba1a88c554366a7ac23f2e84f5e13e6",
    "certificates/drat/miles1500.col_k125.cnf.gz": "ab173f72a7b61c9d385fbc3c182fe05a4427e865dd2b7092292f515536bddc82",
    "certificates/drat/miles1500_k125.drat.gz": "73c28cb1deb2656acf4a99a18ee187bc81579b190702748c5c5b2eb369cb5ed1",
    "certificates/drat/miles750.col_k80.cnf.gz": "acd255bf3d5880c6e30b68f607c001049902e89de4e89a0acab57689c7dbedb1",
    "certificates/drat/miles750_k80.drat.gz": "b26244836c6f78b608bf68c6f3fcf7a8ae639a2cb0b6124e82df077635184713",
    "certificates/drat/mulsol.i.1.col_k136.cnf": "2009df2159e1a179c41ebc595abef4afe0f3d48ff0900823211ccaf2ea11caca",
    "certificates/drat/mulsol.i.2.col_k171.cnf": "2009df2159e1a179c41ebc595abef4afe0f3d48ff0900823211ccaf2ea11caca",
    "certificates/drat/mulsol.i.3.col_k172.cnf": "2009df2159e1a179c41ebc595abef4afe0f3d48ff0900823211ccaf2ea11caca",
    "certificates/drat/mulsol.i.4.col_k173.cnf": "2009df2159e1a179c41ebc595abef4afe0f3d48ff0900823211ccaf2ea11caca",
    "certificates/drat/mulsol.i.5.col_k174.cnf": "2009df2159e1a179c41ebc595abef4afe0f3d48ff0900823211ccaf2ea11caca",
    "certificates/drat/mulsol_i_1_k136.drat": "b40a0875794bf73efb2bfaa41a39382d130099585a3d27046b649a43251e74f2",
    "certificates/drat/mulsol_i_2_k171.drat": "b40a0875794bf73efb2bfaa41a39382d130099585a3d27046b649a43251e74f2",
    "certificates/drat/mulsol_i_3_k172.drat": "b40a0875794bf73efb2bfaa41a39382d130099585a3d27046b649a43251e74f2",
    "certificates/drat/mulsol_i_4_k173.drat": "b40a0875794bf73efb2bfaa41a39382d130099585a3d27046b649a43251e74f2",
    "certificates/drat/mulsol_i_5_k174.drat": "b40a0875794bf73efb2bfaa41a39382d130099585a3d27046b649a43251e74f2",
    "data/dead_end_ledger.csv": "940ef70a3cca5c4b587f3cbb50f1ac0a099da95ccb253ddfaf17e17805ff8c5a",
    "data/dimacs/anna.col": "94907497db819e1375db6f20273cc582f2b6601bfa21e9bdf72b47d3533cf22a",
    "data/dimacs/david.col": "8a75efd18606b87cc2f9a4e0ec87f8b8ca3e237b7ecc710a1ef2f069fe212192",
    "data/dimacs/games120.col": "30bcc1004a11b6cbed6e96727d48e1927e74a36383d966ec04eead8b68cb38f9",
    "data/dimacs/huck.col": "b635483fe5da294e3f35d890969d8f8b31c818e11e2b18521c2e5546fe2eb3ba",
    "data/dimacs/jean.col": "ad92a264160d87a2a55a9e1f0f41a9f584ca11c3f3ea1f6f1a7630d495e81790",
    "data/dimacs/miles1000.col": "8243b080a46a5bd520454f6bb11bb117a99b64d45edc90517b350c0fb4c28ce0",
    "data/dimacs/miles1500.col": "7cdc0783a6bc9d06af9040faec0dbf28d30e56af1dc6126ab35d57bf876c8753",
    "data/dimacs/miles250.col": "7fea68199802d69dd76930b74bf13cdc4da48d1a0c781c8da06688ad6d639206",
    "data/dimacs/miles500.col": "1c2bdc5deffcb265663ef20c81baeea921cf5c2ea18fbfa4aa906d14f90fc473",
    "data/dimacs/miles750.col": "de30585ae89d59e7c7a0600db40387ae780fd9a6f887d853ea9b8065a575afbc",
    "data/dimacs/mulsol.i.1.col": "dd4d55ff7926e4e207c61bebf9cdb6011cd31eead8761aed9ef64343038ca8dd",
    "data/dimacs/mulsol.i.2.col": "850086f76b33d19dd2adb638a4e14fd41848f90f0134bce8828e5fca0eba7126",
    "data/dimacs/mulsol.i.3.col": "d1529e02020620951561f938544cd71fb3b90cbb1d5b92580b6e81fc369b3102",
    "data/dimacs/mulsol.i.4.col": "1e27e3b3d27f404dbdbd112d985ff10040cd07de7210182407a986bdd6cd70d4",
    "data/dimacs/mulsol.i.5.col": "81ac1d8fe383f60fcede906305d78f148da53d91f17a7344afc9a2096f82dd83",
    "data/dimacs/myciel3.col": "45aa999c3142028995869f383e0c1936fb133bdf3b1589ad5633289a3228b2e4",
    "data/dimacs/myciel4.col": "7eb84027ef3ba0a8337c871b4342a06d97ea4a8e31121c9e2cee946f6a49afb3",
    "data/dimacs/myciel5.col": "ed37347e72cac98bef064bf5a39ff2881f47cb2121e3fb8bad3ac68bc175a530",
    "data/dimacs/queen5_5.col": "d3b770332eb3897d35a7332baece51ea7bce99150bb900f49b27eff234d8cfac",
    "data/dimacs/queen6_6.col": "ab44cb3ab4c30b3b9f4b8c8afbdb87947d287af8cdb7428e0f75d17199da512c",
    "data/dimacs/queen7_7.col": "c4646d934b3ded04029da32bb72b62af6f157ff84faf8aefb1496143adfcb983",
    "data/dimacs/queen8_8.col": "1579f7e1cf2d5ab7a0bdd1682a4dad3131084dca54c4690547383dbf44731948",
    "figures/fig1_dimacs_harmonious_bounds.png": "9fcaba230b41f06929b14fca95b6dba3967bec93338d30c799a443122d1e4962",
    "figures/fig2_structured_families_hypercubes_cages.png": "bedea3f59ea06d2afbffb240c585a0cc253d013f2c9e3991ce65f69166f1f2c2",
    "paper/summary.md": "a116e98b871f1cc710327e294887f9551f689201c22c5ad5021a8da1c3fe65ff",
    "src/harm_sat.cpp": "e367cbb985dad99c950cfe77f317fbb4026bd2c91be566c3d1d76f026b0683d0",
    "verifier/verify_drat.cpp": "10511b0c742e562b9e191966db94f546936e1ff90be5684ab20ccea12bb95c8e",
    "witnesses/C5x5.wit": "4ecee320b5112c269ca39d42f698b2a7aeed13cc8a1c6ec8f5d125fd4f328a56",
    "witnesses/C6x6.wit": "7d116dc61a9713cac277ab96dfba11856e10ffd174af7dc573f989ddd6ac3d35",
    "witnesses/C7x7.wit": "cf10243f10f6cbdc1c5bc7c60a30d4b68ca1e3a5cc37e6f65bc75f7ef487a10b",
    "witnesses/C8x8.wit": "65779fde921f941f2fdad678d6c8e8dd538667684b0acd5e7443c7aec7365aa8",
    "witnesses/J6_3.wit": "4584fa38c2c26cc14082929892516a5650ab86dfc68d0a3ccc158a2b5e30a45b",
    "witnesses/J7_3.wit": "558154b412ff51402db28514ba2e6bab8d54a35304eae6a55c50130bfa25bd7c",
    "witnesses/J8_3.wit": "1fd347a9fc149cf37d938eecb6afaeb2cef4c27b1edd705952e92bcdbc041379",
    "witnesses/K7_3.wit": "067c788ebbe5fba772d030c28a36960cb6358c6e48c2ecd18af5b6a3c5c2704e",
    "witnesses/P4x4.wit": "acc9993e651e070ad513ebe47438d9632927805de743bf5a4a266bbc0ce0fd6e",
    "witnesses/P5x5.wit": "8a26a874262157b290b830f92bd080a8fffc8270b41e90e171408263dca066af",
    "witnesses/P6x6.wit": "b781efdd88972a1aabe40b63161f3bbd1f75301183cf019d2c7011c9a043a812",
    "witnesses/P7x7.wit": "fb4defc41b6a4f1cf8835dcb7f172b0bd2f9b49db5e2bc442ba3bf060ba6e0ce",
    "witnesses/P8x8.wit": "e511d6f98177773aceab1647faf11bcca5eafbb0f8b3169c5e2f663b8930843a",
    "witnesses/Q4.wit": "4a920288097260cf4621d7939cb882e24311807c924de982a406afb539a3d382",
    "witnesses/Q5.wit": "c51cede6f2fa819e4b86cb814adfd345443d62c25902de42c3b9cbcb7d6a9140",
    "witnesses/Q6.wit": "76d5db63ad3c22a7f89198fb5b66cd6beb55e1cc0412491d8a1c6e08a2ca38f8",
    "witnesses/Q7.wit": "26afe568efd09bc5e59309b891de8e504dd3bed8aa88f0dc238a2342702898ba",
    "witnesses/anna.wit": "2b7221ca3b0137c3c242e3267a1d1018fe643744a3d16abba6f20a22757667e2",
    "witnesses/balaban10.wit": "0c9cf7f9c178e8c9266ac89f7ef14b5d6dda404f6beb17a52fd9cd7357a13b37",
    "witnesses/games120.wit": "6453bfcc0674c81fb55c56e80286569d34833dd2e4e9809754079bbe5fedbfff",
    "witnesses/gq3_3.wit": "e62aadd6b068435c251b136ed0a6bf85a451bed94d672879d26d26cddbdd1405",
    "witnesses/mcgee.wit": "99628355a8d0ebe189b7aea498902f66fb4b122b937cf368ae85eefe3932264f",
    "witnesses/miles1000.wit": "7486436fcd41d52b00f3ae84bb5aa6dcacc52a5f7b5c3a12ac471e54d1930156",
    "witnesses/miles1500.wit": "e07dad4cdf5ee58c0cee9a5bb6ec6f904725555340ec9cbb6faef3bf5b46e409",
    "witnesses/miles250.wit": "ec20a8c45be5c220dc55db3dee432de9425ec9daaa17928cc0fab118dfae17cd",
    "witnesses/miles500.wit": "7fccd903d8967cf92b0f0f117b754f7f4cc09775a7f7371ed6d2f29e7915f21f",
    "witnesses/miles750.wit": "94669f48c860dfd8fdd995bae24514de241f8444ddab0873015c98a383f4a11d",
    "witnesses/mulsol.i.1.wit": "0cb371396289b819502da99ac13b8a75a605da2b7e03e6f01fb22b180b5ea930",
    "witnesses/mulsol.i.2.wit": "019be48ce128663485fd050f037183345eb645050ed6c314a24362cf64c54081",
    "witnesses/mulsol.i.3.wit": "736862840fd11350f54eeea52f340b5343beefd4cc943388dee1f055ca15fd43",
    "witnesses/mulsol.i.4.wit": "1e809572344b0848261aefdbd35bb085fcd3fa40f6056699c65342f4c590d3e5",
    "witnesses/mulsol.i.5.wit": "2e491b4dc697ae1f131a76f27f9051457312cfff0f7afa4f7702623daac5605c",
}

EXPECTED_MANIFEST_FILES = frozenset(IMMUTABLE_RELEASE_SHA256) | MUTABLE_SCRIPT_FILES
EXPECTED_REPO_FILES = EXPECTED_MANIFEST_FILES | frozenset({"SHA256SUMS.txt"})

EXPECTED_REPO_DIRS: frozenset[str] = frozenset({
    "certificates",
    "certificates/cliques",
    "certificates/drat",
    "data",
    "data/dimacs",
    "figures",
    "paper",
    "src",
    "verifier",
    "witnesses",
})


def require(condition: Any, message: str) -> None:
    """Always-on invariant check raising ValueError even under -O / -OO."""
    if not condition:
        raise ValueError(message)


def _format_int_bounded(value: int) -> str:
    if value.bit_length() > 128:
        return f"<int bit_length={value.bit_length()}>"
    return str(value)


def require_int(
    value: Any,
    name: str,
    *,
    minimum: int | None = None,
    maximum: int | None = None,
) -> int:
    """Require an exact int (explicitly rejecting bool) within optional bounds."""
    if type(value) is not int:
        raise ValueError(f"{name}: expected int, got {type(value).__name__}")
    if minimum is not None and value < minimum:
        raise ValueError(
            f"{name}: value {_format_int_bounded(value)} < minimum {_format_int_bounded(minimum)}"
        )
    if maximum is not None and value > maximum:
        raise ValueError(
            f"{name}: value {_format_int_bounded(value)} > maximum {_format_int_bounded(maximum)}"
        )
    return value


def parse_strict_int(token: str, name: str, *, minimum: int | None = None, maximum: int | None = None) -> int:
    """Parse an ASCII base-10 integer string strictly within optional bounds."""
    require(type(token) is str and bool(STRICT_INT_RE.match(token)), f"{name}: invalid integer token {token!r}")
    require(len(token) <= 32, f"{name}: integer token too long ({len(token)} chars)")
    val = int(token, 10)
    return require_int(val, name, minimum=minimum, maximum=maximum)


def require_clean_str(value: Any, name: str, *, allow_empty: bool = False) -> str:
    """Require a clean UTF-8 str without NUL, CR, forbidden line separators, or surrogates."""
    if type(value) is not str:
        raise ValueError(f"{name}: expected str, got {type(value).__name__}")
    if not allow_empty and not value:
        raise ValueError(f"{name}: string must be non-empty")
    for ch in value:
        code = ord(ch)
        if code == 0 or ch == "\r" or ch in FORBIDDEN_LINE_SEPS or (0xD800 <= code <= 0xDFFF):
            raise ValueError(f"{name}: forbidden character U+{code:04X}")
    return value


def python_subprocess_flags() -> list[str]:
    """Propagate -B and current -O/-OO flags to child Python interpreters."""
    flags = ["-B"]
    if sys.flags.optimize > 0:
        flags.append("-" + ("O" * sys.flags.optimize))
    return flags


def _check_path_str(raw_path: str, label: str = "path") -> None:
    if type(raw_path) is not str:
        raise ValueError(f"{label}: expected str, got {type(raw_path).__name__}")
    if not raw_path:
        raise ValueError(f"{label}: empty path")
    for ch in raw_path:
        code = ord(ch)
        if code == 0 or ch in ("\r", "\n") or ch in FORBIDDEN_LINE_SEPS or (0xD800 <= code <= 0xDFFF):
            raise ValueError(f"{label}: forbidden character U+{code:04X} in path")


def _lstat_existing(path_str: str, label: str) -> os.stat_result:
    try:
        return os.lstat(path_str)
    except OSError as exc:
        raise ValueError(f"{label}: cannot lstat {path_str!r}: {exc}") from exc


def _require_non_symlink_dir(path_str: str, label: str) -> os.stat_result:
    st = _lstat_existing(path_str, label)
    if stat.S_ISLNK(st.st_mode):
        raise ValueError(f"{label}: symlink component rejected at {path_str!r}")
    if not stat.S_ISDIR(st.st_mode):
        raise ValueError(f"{label}: expected directory before traversal at {path_str!r}")
    return st


def _resolve_macos_leading_symlink(comp: str, label: str) -> str | None:
    if sys.platform != "darwin" or comp not in MACOS_LEADING_SYMLINKS:
        return None
    top = "/" + comp
    st = _lstat_existing(top, label)
    if not stat.S_ISLNK(st.st_mode):
        return None
    target = os.readlink(top)
    if target not in (f"private/{comp}", f"/private/{comp}"):
        raise ValueError(f"{label}: unexpected symlink target for {top!r}: {target!r}")
    _require_non_symlink_dir("/private", label)
    resolved = f"/private/{comp}"
    _require_non_symlink_dir(resolved, label)
    return resolved


def resolve_safe_path(
    raw_path: str,
    *,
    expect: str = "any",
    base_dir: Path | None = None,
    allow_missing_leaf: bool = False,
    allow_missing_tail: bool = False,
    label: str = "path",
) -> Path:
    """
    Resolve a raw POSIX path string component-by-component BEFORE any lexical
    collapsing, rejecting symlinks (except macOS /tmp, /var, /etc -> /private/*),
    trailing slashes on non-directories, and '.', '..', or descent through files.
    """
    require(expect in ("any", "file", "dir"), f"{label}: invalid expect mode {expect!r}")
    _check_path_str(raw_path, label)

    has_trailing_slash = len(raw_path) > 1 and raw_path.endswith("/")
    if expect == "file" and has_trailing_slash:
        raise ValueError(f"{label}: trailing slash rejected for file path {raw_path!r}")

    if raw_path.startswith("/"):
        cur = "/"
        parts = raw_path[1:].split("/")
        at_root = True
    else:
        base_str = os.getcwd() if base_dir is None else os.fspath(base_dir)
        cur = str(resolve_safe_path(base_str, expect="dir", label=f"{label} base_dir"))
        parts = raw_path.split("/")
        at_root = False

    if raw_path == "/":
        if expect == "file":
            raise ValueError(f"{label}: root '/' is not a regular file")
        _require_non_symlink_dir("/", label)
        return Path("/")

    missing_started = False
    n_parts = len(parts)

    for idx, comp in enumerate(parts):
        is_last = idx == n_parts - 1

        if comp == "":
            # Leading or repeated slash or trailing slash.
            if missing_started:
                if is_last and has_trailing_slash and expect in ("dir", "any"):
                    continue
                raise ValueError(f"{label}: empty component after missing segment in {raw_path!r}")
            _require_non_symlink_dir(cur, label)
            continue

        if comp == ".":
            if missing_started:
                raise ValueError(f"{label}: '.' after missing component in {raw_path!r}")
            _require_non_symlink_dir(cur, label)
            at_root = cur == "/"
            continue

        if comp == "..":
            if missing_started:
                raise ValueError(f"{label}: '..' after missing component in {raw_path!r}")
            _require_non_symlink_dir(cur, label)
            cur = os.path.dirname(cur) if cur != "/" else "/"
            at_root = cur == "/"
            continue

        if missing_started:
            require(allow_missing_tail, f"{label}: missing parent directory in {raw_path!r}")
            cur = os.path.join(cur, comp)
            continue

        _require_non_symlink_dir(cur, label)

        if at_root and cur == "/":
            mac_resolved = _resolve_macos_leading_symlink(comp, label)
            if mac_resolved is not None:
                cur = mac_resolved
                at_root = False
                continue

        candidate = os.path.join(cur, comp)
        try:
            st = os.lstat(candidate)
        except FileNotFoundError as exc:
            remaining = parts[idx + 1 :]
            if allow_missing_tail:
                # Trailing single slash on a missing dir is permitted; '.'/'..' are never permitted.
                for r_idx, rem in enumerate(remaining):
                    if rem == "" and r_idx == len(remaining) - 1 and expect in ("dir", "any"):
                        continue
                    if rem in ("", ".", ".."):
                        raise ValueError(
                            f"{label}: invalid component {rem!r} after missing segment in {raw_path!r}"
                        ) from exc
                cur = candidate
                missing_started = True
                at_root = False
                continue
            if allow_missing_leaf and is_last and not has_trailing_slash:
                cur = candidate
                missing_started = True
                at_root = False
                continue
            raise ValueError(f"{label}: path does not exist: {candidate!r}") from exc
        except OSError as exc:
            raise ValueError(f"{label}: cannot lstat {candidate!r}: {exc}") from exc

        if stat.S_ISLNK(st.st_mode):
            raise ValueError(f"{label}: symlink component rejected at {candidate!r}")

        cur = candidate
        at_root = False

    if not missing_started:
        st_final = _lstat_existing(cur, label)
        if stat.S_ISLNK(st_final.st_mode):
            raise ValueError(f"{label}: symlink rejected at {cur!r}")
        if has_trailing_slash and not stat.S_ISDIR(st_final.st_mode):
            raise ValueError(f"{label}: trailing slash on non-directory {raw_path!r}")
        if expect == "file" and not stat.S_ISREG(st_final.st_mode):
            raise ValueError(f"{label}: expected regular file at {cur!r}")
        if expect == "dir" and not stat.S_ISDIR(st_final.st_mode):
            raise ValueError(f"{label}: expected directory at {cur!r}")

    return Path(cur)


def read_regular_bytes(
    raw_path: str | os.PathLike[str],
    *,
    max_bytes: int | None = None,
    base_dir: Path | None = None,
    label: str = "file",
) -> bytes:
    """
    Read a regular non-symlink file non-blockingly using pre-open lstat,
    O_RDONLY | O_NOFOLLOW | O_NONBLOCK, and post-open fstat verification.
    FIFOs, devices, sockets, directories, and symlinks fail immediately.
    """
    raw_str = os.fspath(raw_path)
    safe_path = resolve_safe_path(raw_str, expect="file", base_dir=base_dir, label=label)
    path_s = str(safe_path)

    st = _lstat_existing(path_s, label)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        raise ValueError(f"{label}: not a regular non-symlink file: {path_s!r}")

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path_s, flags)
    except OSError as exc:
        raise ValueError(f"{label}: failed to open {path_s!r}: {exc}") from exc

    try:
        fst = os.fstat(fd)
        if not stat.S_ISREG(fst.st_mode):
            raise ValueError(f"{label}: opened fd is not a regular file: {path_s!r}")
        if (fst.st_dev, fst.st_ino) != (st.st_dev, st.st_ino):
            raise ValueError(f"{label}: file identity changed between lstat and open: {path_s!r}")
        if max_bytes is not None and fst.st_size > max_bytes:
            raise ValueError(
                f"{label}: size {fst.st_size} exceeds limit {max_bytes} for {path_s!r}"
            )
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if max_bytes is not None and total > max_bytes:
                raise ValueError(f"{label}: read size exceeded limit {max_bytes} for {path_s!r}")
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


def decode_strict_utf8_lf(
    raw: bytes,
    label: str = "file",
    *,
    require_trailing_lf: bool = True,
    allow_empty: bool = False,
) -> str:
    """
    Decode raw bytes as strict UTF-8 LF-only text, rejecting UTF-8 BOM, NUL,
    CR, non-LF Unicode line/vertical separators, unpaired surrogates, and
    missing trailing LF.
    """
    if type(raw) is not bytes:
        raise ValueError(f"{label}: expected bytes, got {type(raw).__name__}")
    if raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{label}: UTF-8 BOM is forbidden")
    if b"\x00" in raw:
        raise ValueError(f"{label}: NUL byte is forbidden")
    if b"\r" in raw:
        raise ValueError(f"{label}: CR byte is forbidden (LF-only required)")
    if not raw:
        if allow_empty:
            return ""
        raise ValueError(f"{label}: empty text file is forbidden")
    if require_trailing_lf and not raw.endswith(b"\n"):
        raise ValueError(f"{label}: missing trailing LF")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{label}: invalid UTF-8: {exc}") from exc
    for ch in text:
        code = ord(ch)
        if ch in FORBIDDEN_LINE_SEPS or (0xD800 <= code <= 0xDFFF):
            raise ValueError(f"{label}: forbidden character U+{code:04X}")
    return text


def split_lf_lines(text: str) -> list[str]:
    """Split LF-only text strictly on U+000A newline boundaries."""
    if not text:
        return []
    if text.endswith("\n"):
        return text[:-1].split("\n")
    return text.split("\n")


def _strict_parse_constant(token: str) -> Any:
    raise ValueError(f"JSON: non-standard constant {token!r} is forbidden")


def _strict_parse_int(token: str) -> int:
    if token.startswith("-0"):
        raise ValueError(f"JSON: negative zero integer {token!r} is forbidden")
    return int(token, 10)


def _strict_parse_float(token: str) -> float:
    val = float(token)
    if not math.isfinite(val):
        raise ValueError(f"JSON: float overflow/non-finite value {token!r}")
    if val == 0.0:
        if token.startswith("-"):
            raise ValueError(f"JSON: negative zero float {token!r} is forbidden")
        mantissa = token.lower().split("e", 1)[0]
        if any(ch in "123456789" for ch in mantissa):
            raise ValueError(f"JSON: float underflow to zero for {token!r}")
    return val


def _strict_object_pairs_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in pairs:
        require_clean_str(key, "JSON key", allow_empty=True)
        if key in out:
            raise ValueError(f"JSON: duplicate object key {key!r}")
        out[key] = val
    return out


def _validate_json_tree(obj: Any, label: str, depth: int = 0) -> None:
    require(depth <= 64, f"{label}: JSON nesting depth exceeded")
    if obj is None or type(obj) is bool or type(obj) is int:
        return
    if type(obj) is float:
        require(math.isfinite(obj), f"{label}: non-finite float in JSON")
        return
    if type(obj) is str:
        require_clean_str(obj, label, allow_empty=True)
        return
    if type(obj) is list:
        for item in obj:
            _validate_json_tree(item, label, depth + 1)
        return
    if type(obj) is dict:
        for key, val in obj.items():
            require_clean_str(key, label, allow_empty=True)
            _validate_json_tree(val, label, depth + 1)
        return
    raise ValueError(f"{label}: unexpected JSON value type {type(obj).__name__}")


def parse_strict_json(text: str, label: str = "JSON") -> Any:
    """Single strict JSON parser rejecting duplicate keys, -0, -0.0, NaN/Inf, overflow/underflow."""
    require_clean_str(text, label, allow_empty=False)
    try:
        parsed = json.loads(
            text,
            parse_constant=_strict_parse_constant,
            parse_int=_strict_parse_int,
            parse_float=_strict_parse_float,
            object_pairs_hook=_strict_object_pairs_hook,
        )
    except ValueError as exc:
        raise ValueError(f"{label}: {exc}") from exc
    _validate_json_tree(parsed, label)
    return parsed


def dump_strict_json(obj: Any) -> str:
    """Serialize JSON strictly with allow_nan=False and trailing LF."""
    _validate_json_tree(obj, "JSON output")
    return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def validate_orcid(orcid: str, label: str = "ORCID") -> None:
    """Validate strict ASCII ORCID format and ISO 7064 MOD 11-2 checksum."""
    require_clean_str(orcid, label)
    require(orcid.isascii(), f"{label}: must be strictly ASCII")
    require(bool(ORCID_RE.match(orcid)), f"{label}: invalid format {orcid!r}")
    digits = orcid.replace("-", "")
    total = 0
    for ch in digits[:15]:
        total = (total + (ord(ch) - 48)) * 2
    remainder = total % 11
    result = (12 - remainder) % 11
    expected_check = "X" if result == 10 else str(result)
    require(
        digits[15] == expected_check,
        f"{label}: ISO 7064 MOD 11-2 check digit mismatch for {orcid!r}",
    )


def validate_zenodo_metadata(raw_bytes: bytes) -> dict[str, Any]:
    """Validate .zenodo.json against a closed schema and verify creator ORCID checksum."""
    text = decode_strict_utf8_lf(raw_bytes, label=".zenodo.json", require_trailing_lf=True)
    data = parse_strict_json(text, label=".zenodo.json")
    require(type(data) is dict, ".zenodo.json: top-level JSON must be an object")

    keys = set(data.keys())
    extra = keys - ZENODO_TOP_KEYS
    missing = ZENODO_TOP_KEYS - keys
    require(not extra, f".zenodo.json: unexpected top-level keys {sorted(extra)}")
    require(not missing, f".zenodo.json: missing required top-level keys {sorted(missing)}")

    require_clean_str(data["title"], ".zenodo.json title")
    require(data["upload_type"] == "software", ".zenodo.json: upload_type must be 'software'")
    require_clean_str(data["description"], ".zenodo.json description")
    require_clean_str(data["license"], ".zenodo.json license")

    creators = data["creators"]
    require(type(creators) is list and len(creators) >= 1, ".zenodo.json: creators must be non-empty list")
    found_expected_creator = False
    for idx, creator in enumerate(creators):
        require(type(creator) is dict, f".zenodo.json: creator[{idx}] must be an object")
        c_keys = set(creator.keys())
        require(
            c_keys <= ZENODO_CREATOR_KEYS and "name" in c_keys and "orcid" in c_keys,
            f".zenodo.json: creator[{idx}] invalid keys {sorted(c_keys)}",
        )
        name = require_clean_str(creator["name"], f".zenodo.json creator[{idx}].name")
        if "affiliation" in creator:
            require_clean_str(creator["affiliation"], f".zenodo.json creator[{idx}].affiliation")
        orcid = require_clean_str(creator["orcid"], f".zenodo.json creator[{idx}].orcid")
        validate_orcid(orcid, label=f".zenodo.json creator[{idx}].orcid")
        if name == EXPECTED_CREATOR_NAME and orcid == EXPECTED_CREATOR_ORCID:
            found_expected_creator = True
    require(
        found_expected_creator,
        f".zenodo.json: missing expected creator {EXPECTED_CREATOR_NAME!r} ({EXPECTED_CREATOR_ORCID})",
    )

    keywords = data["keywords"]
    require(type(keywords) is list and len(keywords) >= 1, ".zenodo.json: keywords must be non-empty list")
    seen_kw: set[str] = set()
    for idx, kw in enumerate(keywords):
        kw_s = require_clean_str(kw, f".zenodo.json keywords[{idx}]")
        require(kw_s not in seen_kw, f".zenodo.json: duplicate keyword {kw_s!r}")
        seen_kw.add(kw_s)

    rel_ids = data["related_identifiers"]
    require(
        type(rel_ids) is list and len(rel_ids) >= 1,
        ".zenodo.json: related_identifiers must be non-empty list",
    )
    for idx, item in enumerate(rel_ids):
        require(type(item) is dict, f".zenodo.json: related_identifiers[{idx}] must be an object")
        r_keys = set(item.keys())
        require(
            r_keys == ZENODO_RELATED_KEYS,
            f".zenodo.json: related_identifiers[{idx}] invalid keys {sorted(r_keys)}",
        )
        require_clean_str(item["identifier"], f".zenodo.json related_identifiers[{idx}].identifier")
        rel = require_clean_str(item["relation"], f".zenodo.json related_identifiers[{idx}].relation")
        scheme = require_clean_str(item["scheme"], f".zenodo.json related_identifiers[{idx}].scheme")
        require(rel in ZENODO_ALLOWED_RELATIONS, f".zenodo.json: disallowed relation {rel!r}")
        require(scheme in ZENODO_ALLOWED_SCHEMES, f".zenodo.json: disallowed scheme {scheme!r}")

    return data


def _validate_git_ref_component(comp: str, label: str) -> None:
    require(bool(comp), f"{label}: empty ref component")
    require(comp.isascii(), f"{label}: non-ASCII ref component {comp!r}")
    require(not comp.startswith("."), f"{label}: ref component starts with '.': {comp!r}")
    require(not comp.endswith("."), f"{label}: ref component ends with '.': {comp!r}")
    require(not comp.endswith(".lock"), f"{label}: ref component ends with '.lock': {comp!r}")
    require(".." not in comp, f"{label}: ref component contains '..': {comp!r}")
    require("@{" not in comp, f"{label}: ref component contains '@{{': {comp!r}")
    for ch in comp:
        code = ord(ch)
        if code < 0x20 or code == 0x7F or ch in " ~^:?*[\\":
            raise ValueError(f"{label}: forbidden character {ch!r} in ref component {comp!r}")


def _validate_git_ref_name(ref_name: str, label: str = "git ref") -> None:
    require(type(ref_name) is str and bool(ref_name), f"{label}: empty ref name")
    require(ref_name.isascii(), f"{label}: non-ASCII ref name")
    require(ref_name.startswith("refs/"), f"{label}: ref must start with 'refs/': {ref_name!r}")
    require(not ref_name.endswith("/"), f"{label}: ref must not end with '/': {ref_name!r}")
    require("//" not in ref_name, f"{label}: ref must not contain '//': {ref_name!r}")
    require(".." not in ref_name, f"{label}: ref must not contain '..': {ref_name!r}")
    require("@{" not in ref_name, f"{label}: ref must not contain '@{{': {ref_name!r}")
    require(ref_name != "@", f"{label}: ref must not be '@'")
    parts = ref_name.split("/")
    require(len(parts) >= 2, f"{label}: ref must have a sub-path under refs/: {ref_name!r}")
    for comp in parts:
        _validate_git_ref_component(comp, label)


def _validate_git_ref_content(raw: bytes, label: str) -> None:
    text = decode_strict_utf8_lf(raw, label=label, require_trailing_lf=True)
    lines = split_lf_lines(text)
    require(len(lines) == 1, f"{label}: expected single line, got {len(lines)}")
    line = lines[0]
    if line.startswith("ref: "):
        _validate_git_ref_name(line[5:], label=label)
    else:
        require(bool(HEX40_RE.match(line)), f"{label}: invalid object id or symref {line!r}")


def _raise_walk_error(exc: OSError) -> None:
    raise ValueError(f"Directory traversal failed: {exc}") from exc


def validate_git_directory(git_dir: Path) -> None:
    """Strictly validate top-level .git structure, refs, objects, HEAD, and config."""
    git_str = str(git_dir)
    st_git = _lstat_existing(git_str, ".git")
    require(not stat.S_ISLNK(st_git.st_mode), ".git: must not be a symlink")
    require(stat.S_ISDIR(st_git.st_mode), ".git: must be a directory")

    try:
        top_entries = sorted(os.listdir(git_str))
    except OSError as exc:
        raise ValueError(f".git: unreadable directory: {exc}") from exc

    for name in top_entries:
        entry_path = os.path.join(git_str, name)
        st = _lstat_existing(entry_path, f".git/{name}")
        require(not stat.S_ISLNK(st.st_mode), f".git/{name}: symlink forbidden")
        require(not name.lower().endswith(".py"), f".git/{name}: .py file forbidden")
        if stat.S_ISDIR(st.st_mode):
            require(name in ALLOWED_GIT_TOP_DIRS, f".git/{name}: unexpected top-level directory")
        elif stat.S_ISREG(st.st_mode):
            require(name in ALLOWED_GIT_TOP_FILES, f".git/{name}: unexpected top-level file")
        else:
            raise ValueError(f".git/{name}: non-regular file forbidden")

    # Validate required HEAD and config files.
    head_bytes = read_regular_bytes(os.path.join(git_str, "HEAD"), max_bytes=4096, label=".git/HEAD")
    _validate_git_ref_content(head_bytes, label=".git/HEAD")

    cfg_bytes = read_regular_bytes(os.path.join(git_str, "config"), max_bytes=1024 * 1024, label=".git/config")
    cfg_text = decode_strict_utf8_lf(cfg_bytes, label=".git/config", require_trailing_lf=True)
    cfg_lines = [ln.strip() for ln in split_lf_lines(cfg_text)]
    require("[core]" in cfg_lines, ".git/config: missing [core] section")

    # Walk entire .git subtree strictly (followlinks=False, onerror raises).
    for dirpath, dirnames, filenames in os.walk(git_str, topdown=True, onerror=_raise_walk_error, followlinks=False):
        rel_dir = os.path.relpath(dirpath, git_str)
        rel_posix = "" if rel_dir == "." else rel_dir.replace(os.sep, "/")

        # Verify every directory entry via lstat (no symlinks, no non-dirs, readable).
        for dname in dirnames:
            dpath = os.path.join(dirpath, dname)
            st = _lstat_existing(dpath, f".git/{dname}")
            require(not stat.S_ISLNK(st.st_mode), f".git: symlink directory forbidden at {dpath!r}")
            require(stat.S_ISDIR(st.st_mode), f".git: non-directory entry {dpath!r}")
            require(not dname.lower().endswith(".py"), f".git: .py directory name forbidden at {dpath!r}")
            # Confirm directory is readable now.
            try:
                os.listdir(dpath)
            except OSError as exc:
                raise ValueError(f".git: unreadable subdirectory {dpath!r}: {exc}") from exc

        for fname in filenames:
            fpath = os.path.join(dirpath, fname)
            st = _lstat_existing(fpath, f".git/{fname}")
            require(not stat.S_ISLNK(st.st_mode), f".git: symlink file forbidden at {fpath!r}")
            require(stat.S_ISREG(st.st_mode), f".git: non-regular file forbidden at {fpath!r}")
            require(not fname.lower().endswith(".py"), f".git: .py file forbidden at {fpath!r}")

        # Strict rules for .git/objects and its subdirectories.
        if rel_posix == "objects":
            require(not filenames, f".git/objects: stray top-level files forbidden: {filenames}")
            for dname in dirnames:
                require(
                    dname in ("info", "pack") or bool(HEX2_RE.match(dname)),
                    f".git/objects: unexpected subdirectory {dname!r}",
                )
        elif rel_posix == "objects/info":
            for dname in dirnames:
                require(
                    dname in ALLOWED_GIT_OBJECTS_INFO_DIRS,
                    f".git/objects/info: unexpected subdirectory {dname!r}",
                )
            for fname in filenames:
                require(
                    fname in ALLOWED_GIT_OBJECTS_INFO_FILES,
                    f".git/objects/info: unexpected file {fname!r}",
                )
        elif rel_posix == "objects/info/commit-graphs":
            require(not dirnames, f".git/objects/info/commit-graphs: unexpected subdirs {dirnames}")
            for fname in filenames:
                require(
                    fname == "commit-graph-chain" or bool(GRAPH_FILE_RE.match(fname)),
                    f".git/objects/info/commit-graphs: unexpected file {fname!r}",
                )
        elif rel_posix == "objects/pack":
            require(not dirnames, f".git/objects/pack: subdirectories forbidden: {dirnames}")
            for fname in filenames:
                require(
                    fname == "multi-pack-index" or bool(PACK_FILE_RE.match(fname)),
                    f".git/objects/pack: unexpected file {fname!r}",
                )
        elif rel_posix.startswith("objects/"):
            obj_sub = rel_posix[len("objects/") :]
            if "/" not in obj_sub and HEX2_RE.match(obj_sub):
                require(not dirnames, f".git/{rel_posix}: nested subdirectories forbidden: {dirnames}")
                for fname in filenames:
                    require(
                        bool(HEX38_RE.match(fname)),
                        f".git/{rel_posix}: invalid loose object name {fname!r}",
                    )
            else:
                raise ValueError(f".git/{rel_posix}: unexpected objects path")
        elif rel_posix == "info":
            require(not dirnames, f".git/info: subdirectories forbidden: {dirnames}")
            for fname in filenames:
                require(fname in ALLOWED_GIT_INFO_FILES, f".git/info: unexpected file {fname!r}")
        elif rel_posix == "refs" or rel_posix.startswith("refs/"):
            for dname in dirnames:
                _validate_git_ref_component(dname, label=f".git/{rel_posix}/{dname}")
            for fname in filenames:
                ref_path = f"{rel_posix}/{fname}"
                _validate_git_ref_name(ref_path, label=f".git/{ref_path}")
                ref_bytes = read_regular_bytes(
                    os.path.join(dirpath, fname), max_bytes=4096, label=f".git/{ref_path}"
                )
                _validate_git_ref_content(ref_bytes, label=f".git/{ref_path}")


def _paeth_predictor(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _check_indexed_palette_bounds_unfiltered(
    inflated: bytes, width: int, height: int, bit_depth: int, plte_entries: int, label: str
) -> None:
    """Reconstruct non-interlaced indexed scanlines and verify every palette index < plte_entries."""
    row_bytes = (width * bit_depth + 7) // 8
    stride = 1 + row_bytes
    prev_row = bytearray(row_bytes)
    mask = (1 << bit_depth) - 1
    samples_per_byte = 8 // bit_depth

    for y in range(height):
        offset = y * stride
        ftype = inflated[offset]
        raw_row = inflated[offset + 1 : offset + stride]
        cur_row = bytearray(row_bytes)
        if ftype == 0:
            cur_row[:] = raw_row
        elif ftype == 1:
            for i in range(row_bytes):
                left = cur_row[i - 1] if i >= 1 else 0
                cur_row[i] = (raw_row[i] + left) & 0xFF
        elif ftype == 2:
            for i in range(row_bytes):
                cur_row[i] = (raw_row[i] + prev_row[i]) & 0xFF
        elif ftype == 3:
            for i in range(row_bytes):
                left = cur_row[i - 1] if i >= 1 else 0
                cur_row[i] = (raw_row[i] + ((left + prev_row[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(row_bytes):
                left = cur_row[i - 1] if i >= 1 else 0
                up = prev_row[i]
                up_left = prev_row[i - 1] if i >= 1 else 0
                cur_row[i] = (raw_row[i] + _paeth_predictor(left, up, up_left)) & 0xFF
        else:
            raise ValueError(f"{label}: invalid PNG filter byte {ftype} at row {y}")

        if bit_depth == 8:
            for val in cur_row:
                if val >= plte_entries:
                    raise ValueError(
                        f"{label}: palette index {val} out of bounds (plte_entries={plte_entries})"
                    )
        else:
            col = 0
            for byte_val in cur_row:
                for shift_idx in range(samples_per_byte):
                    if col >= width:
                        break
                    shift = 8 - bit_depth * (shift_idx + 1)
                    idx_val = (byte_val >> shift) & mask
                    if idx_val >= plte_entries:
                        raise ValueError(
                            f"{label}: palette index {idx_val} out of bounds (plte_entries={plte_entries})"
                        )
                    col += 1
        prev_row = cur_row


def validate_png_bytes(
    raw: bytes,
    *,
    max_bytes: int = MAX_PNG_BYTES,
    expected_size: tuple[int, int] | None = None,
    expected_mode: str | None = None,
    expected_pixel_sha256: str | None = None,
    require_pillow: bool = False,
    label: str = "PNG",
) -> dict[str, Any]:
    """
    Perform strict PNG structural, CRC32, chunk-ordering, zlib/scanline,
    filter-byte, palette-bounds, and Pillow verify()/load() validation.
    """
    require(type(raw) is bytes, f"{label}: expected bytes")
    require(len(raw) >= 33, f"{label}: PNG too short ({len(raw)} bytes)")
    require(len(raw) <= max_bytes, f"{label}: PNG size {len(raw)} exceeds limit {max_bytes}")
    require(raw[:8] == b"\x89PNG\r\n\x1a\n", f"{label}: invalid PNG magic signature")

    pos = 8
    ihdr_seen = False
    plte_seen = False
    idat_started = False
    idat_ended = False
    iend_seen = False
    plte_entries = 0
    idat_chunks: list[bytes] = []
    chunk_idx = 0

    width = height = bit_depth = color_type = compression = filter_method = interlace = 0

    valid_depths: dict[int, frozenset[int]] = {
        0: frozenset({1, 2, 4, 8, 16}),
        2: frozenset({8, 16}),
        3: frozenset({1, 2, 4, 8}),
        4: frozenset({8, 16}),
        6: frozenset({8, 16}),
    }
    channels_by_type = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    known_critical = {b"IHDR", b"PLTE", b"IDAT", b"IEND"}

    while pos < len(raw):
        require(pos + 12 <= len(raw), f"{label}: truncated chunk header at offset {pos}")
        length = struct.unpack(">I", raw[pos : pos + 4])[0]
        require(length <= 0x7FFFFFFF, f"{label}: chunk length exceeds 2^31 - 1")
        ctype = raw[pos + 4 : pos + 8]
        for b in ctype:
            if not ((65 <= b <= 90) or (97 <= b <= 122)):
                raise ValueError(f"{label}: invalid chunk type bytes {ctype!r}")
        require(pos + 12 + length <= len(raw), f"{label}: truncated chunk payload/CRC for {ctype!r}")

        data = raw[pos + 8 : pos + 8 + length]
        stored_crc = struct.unpack(">I", raw[pos + 8 + length : pos + 12 + length])[0]
        calc_crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        require(
            calc_crc == stored_crc,
            f"{label}: CRC32 mismatch in chunk {ctype.decode('ascii')}",
        )
        pos += 12 + length

        if chunk_idx == 0:
            require(ctype == b"IHDR", f"{label}: first chunk must be IHDR, got {ctype.decode('ascii')}")

        is_critical = (ctype[0] & 0x20) == 0
        if is_critical and ctype not in known_critical:
            raise ValueError(f"{label}: unknown critical chunk {ctype.decode('ascii')}")

        if ctype == b"IHDR":
            require(not ihdr_seen, f"{label}: duplicate IHDR chunk")
            require(length == 13, f"{label}: IHDR chunk must be 13 bytes, got {length}")
            width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(
                ">IIBBBBB", data
            )
            require(1 <= width <= 65535 and 1 <= height <= 65535, f"{label}: invalid dimensions {width}x{height}")
            require(color_type in valid_depths, f"{label}: invalid color_type {color_type}")
            require(
                bit_depth in valid_depths[color_type],
                f"{label}: invalid bit_depth {bit_depth} for color_type {color_type}",
            )
            require(compression == 0, f"{label}: unsupported compression method {compression}")
            require(filter_method == 0, f"{label}: unsupported filter method {filter_method}")
            require(interlace in (0, 1), f"{label}: unsupported interlace method {interlace}")
            ihdr_seen = True
        elif ctype == b"PLTE":
            require(not plte_seen, f"{label}: duplicate PLTE chunk")
            require(not idat_started, f"{label}: PLTE chunk must precede IDAT")
            require(color_type not in (0, 4), f"{label}: PLTE forbidden for grayscale color_type={color_type}")
            require(length > 0 and length % 3 == 0, f"{label}: PLTE length {length} not positive multiple of 3")
            plte_entries = length // 3
            require(plte_entries <= 256, f"{label}: PLTE has {plte_entries} > 256 entries")
            if color_type == 3:
                max_plte_bytes = 3 * (1 << bit_depth)
                require(
                    length <= max_plte_bytes,
                    f"{label}: PLTE length {length} exceeds {max_plte_bytes} for bit_depth={bit_depth}",
                )
            plte_seen = True
        elif ctype == b"IDAT":
            require(not idat_ended, f"{label}: non-contiguous IDAT chunk")
            if color_type == 3:
                require(plte_seen, f"{label}: indexed PNG missing PLTE before IDAT")
            idat_started = True
            idat_chunks.append(data)
        else:
            if idat_started:
                idat_ended = True

        if ctype == b"IEND":
            require(length == 0, f"{label}: IEND chunk must be empty, got {length} bytes")
            require(pos == len(raw), f"{label}: trailing bytes after IEND ({len(raw) - pos} bytes)")
            iend_seen = True
            break

        chunk_idx += 1

    require(ihdr_seen and idat_started and iend_seen, f"{label}: missing required IHDR/IDAT/IEND chunks")

    channels = channels_by_type[color_type]
    if interlace == 0:
        row_bytes = (width * channels * bit_depth + 7) // 8
        expected_uncompressed = height * (1 + row_bytes)
        pass_shapes = [(height, row_bytes)]
    else:
        adam7 = (
            (0, 0, 8, 8),
            (4, 0, 8, 8),
            (0, 4, 4, 8),
            (2, 0, 4, 4),
            (0, 2, 2, 4),
            (1, 0, 2, 2),
            (0, 1, 1, 2),
        )
        expected_uncompressed = 0
        pass_shapes = []
        for x0, y0, dx, dy in adam7:
            pw = (width - x0 + dx - 1) // dx if width > x0 else 0
            ph = (height - y0 + dy - 1) // dy if height > y0 else 0
            if pw > 0 and ph > 0:
                rb = (pw * channels * bit_depth + 7) // 8
                expected_uncompressed += ph * (1 + rb)
                pass_shapes.append((ph, rb))

    dobj = zlib.decompressobj()
    try:
        inflated = dobj.decompress(b"".join(idat_chunks), expected_uncompressed + 1)
        require(
            len(inflated) <= expected_uncompressed,
            f"{label}: inflated IDAT exceeds expected scanline size {expected_uncompressed}",
        )
        inflated += dobj.flush()
    except zlib.error as exc:
        raise ValueError(f"{label}: zlib decompression failed: {exc}") from exc

    require(dobj.eof, f"{label}: truncated zlib stream in IDAT")
    require(dobj.unused_data == b"", f"{label}: trailing unused_data after zlib stream in IDAT")
    require(dobj.unconsumed_tail == b"", f"{label}: unconsumed_tail remaining in zlib stream")
    require(
        len(inflated) == expected_uncompressed,
        f"{label}: scanline byte length {len(inflated)} != expected {expected_uncompressed}",
    )

    cursor = 0
    for ph, rb in pass_shapes:
        stride = 1 + rb
        for row_idx in range(ph):
            ftype = inflated[cursor]
            if ftype not in (0, 1, 2, 3, 4):
                raise ValueError(f"{label}: invalid PNG filter byte {ftype} at row {row_idx}")
            cursor += stride
    require(cursor == expected_uncompressed, f"{label}: scanline walk length mismatch")

    if color_type == 3 and interlace == 0:
        _check_indexed_palette_bounds_unfiltered(inflated, width, height, bit_depth, plte_entries, label)

    pil_mode: str | None = None
    pixel_sha256: str | None = None
    try:
        from PIL import Image  # type: ignore[import-not-found]
    except ImportError:
        Image = None

    if require_pillow:
        require(Image is not None, f"{label}: Pillow is required for PNG verification")

    if Image is not None:
        try:
            with Image.open(io.BytesIO(raw)) as im_verify:
                im_verify.verify()
            with Image.open(io.BytesIO(raw)) as im_load:
                im_load.load()
                require(
                    im_load.size == (width, height),
                    f"{label}: Pillow size {im_load.size} != IHDR {(width, height)}",
                )
                pil_mode = im_load.mode
                if color_type == 3 and im_load.mode == "P":
                    extrema = im_load.getextrema()
                    require(
                        type(extrema) is tuple and len(extrema) == 2 and extrema[1] < plte_entries,
                        f"{label}: Pillow palette index {extrema} out of bounds (plte_entries={plte_entries})",
                    )
                if expected_mode is not None:
                    require(
                        im_load.mode == expected_mode,
                        f"{label}: mode {im_load.mode!r} != expected {expected_mode!r}",
                    )
                if expected_pixel_sha256 is not None:
                    pixel_sha256 = hashlib.sha256(im_load.tobytes()).hexdigest()
                    require(
                        pixel_sha256 == expected_pixel_sha256,
                        f"{label}: rendered pixel SHA-256 {pixel_sha256} != expected {expected_pixel_sha256}",
                    )
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"{label}: Pillow verification failed: {exc}") from exc

    if expected_size is not None:
        require((width, height) == expected_size, f"{label}: size {(width, height)} != expected {expected_size}")

    return {
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "byte_size": len(raw),
        "mode": pil_mode,
        "pixel_sha256": pixel_sha256,
    }


def read_cached_repo_bytes(
    repo_root: Path,
    rel_path: str,
    bytes_cache: dict[str, bytes],
    *,
    max_bytes: int = MAX_REPO_FILE_BYTES,
) -> bytes:
    """Read a repository file at most once per run into bytes_cache."""
    require_clean_str(rel_path, "rel_path")
    require(not rel_path.startswith("/") and "\\" not in rel_path, f"Invalid repo-relative path: {rel_path!r}")
    if rel_path in bytes_cache:
        return bytes_cache[rel_path]
    raw = read_regular_bytes(rel_path, max_bytes=max_bytes, base_dir=repo_root, label=rel_path)
    bytes_cache[rel_path] = raw
    return raw


def collect_protected_inodes(
    repo_root: Path,
    *,
    exclude_rels: frozenset[str] = frozenset(),
) -> set[tuple[int, int]]:
    """
    Collect (st_dev, st_ino) for all regular files in the repository (including
    all files inside .git/) except any explicitly excluded canonical paths.
    """
    protected: set[tuple[int, int]] = set()
    root_str = str(repo_root)
    for dirpath, dirnames, filenames in os.walk(root_str, topdown=True, onerror=_raise_walk_error, followlinks=False):
        rel_dir = os.path.relpath(dirpath, root_str)
        rel_prefix = "" if rel_dir == "." else rel_dir.replace(os.sep, "/") + "/"
        for fname in filenames:
            rel_posix = rel_prefix + fname
            if rel_posix in exclude_rels:
                continue
            fpath = os.path.join(dirpath, fname)
            st = _lstat_existing(fpath, rel_posix)
            if stat.S_ISREG(st.st_mode):
                protected.add((st.st_dev, st.st_ino))
    return protected


def scan_repo_inventory(
    repo_root: Path,
    *,
    allow_missing_rels: frozenset[str] = frozenset(),
) -> tuple[set[str], bool]:
    """
    Recursively audit the repository tree (followlinks=False, onerror raises):
      - Zero symlink directories or files anywhere in the repo.
      - Zero non-regular files (FIFOs, sockets, device nodes).
      - Exact allowed directory and file inventory (no surplus files/dirs).
    Returns (discovered_rel_files, has_top_level_git).
    """
    root_str = str(repo_root)
    _require_non_symlink_dir(root_str, "repo_root")

    discovered_files: set[str] = set()
    discovered_dirs: set[str] = set()
    has_git = False

    for dirpath, dirnames, filenames in os.walk(root_str, topdown=True, onerror=_raise_walk_error, followlinks=False):
        rel_dir = os.path.relpath(dirpath, root_str)
        rel_prefix = "" if rel_dir == "." else rel_dir.replace(os.sep, "/")

        kept_dirs: list[str] = []
        for dname in list(dirnames):
            dpath = os.path.join(dirpath, dname)
            st = _lstat_existing(dpath, dname)
            require(not stat.S_ISLNK(st.st_mode), f"Repository symlink directory forbidden: {dpath!r}")
            require(stat.S_ISDIR(st.st_mode), f"Repository non-directory entry: {dpath!r}")
            rel_sub = dname if not rel_prefix else f"{rel_prefix}/{dname}"
            if rel_sub == ".git":
                has_git = True
                continue
            require(rel_sub in EXPECTED_REPO_DIRS, f"Unexpected repository directory: {rel_sub!r}")
            discovered_dirs.add(rel_sub)
            kept_dirs.append(dname)
        dirnames[:] = kept_dirs

        for fname in filenames:
            fpath = os.path.join(dirpath, fname)
            st = _lstat_existing(fpath, fname)
            require(not stat.S_ISLNK(st.st_mode), f"Repository symlink file forbidden: {fpath!r}")
            require(stat.S_ISREG(st.st_mode), f"Repository non-regular file forbidden: {fpath!r}")
            rel_file = fname if not rel_prefix else f"{rel_prefix}/{fname}"
            require(rel_file in EXPECTED_REPO_FILES, f"Unexpected surplus repository file: {rel_file!r}")
            discovered_files.add(rel_file)

    missing_dirs = EXPECTED_REPO_DIRS - discovered_dirs
    require(not missing_dirs, f"Missing expected repository directories: {sorted(missing_dirs)}")

    required_files = EXPECTED_REPO_FILES - allow_missing_rels
    missing_files = required_files - discovered_files
    require(not missing_files, f"Missing expected repository files: {sorted(missing_files)}")

    return discovered_files, has_git


def parse_sha256sums(raw: bytes) -> dict[str, str]:
    """Parse SHA256SUMS.txt strictly (UTF-8 LF-only, sorted paths, exact format)."""
    text = decode_strict_utf8_lf(raw, label="SHA256SUMS.txt", require_trailing_lf=True)
    lines = split_lf_lines(text)
    require(len(lines) >= 1, "SHA256SUMS.txt: empty manifest")
    entries: dict[str, str] = {}
    ordered_paths: list[str] = []

    for idx, line in enumerate(lines, start=1):
        parts = line.split("  ", 1)
        require(len(parts) == 2, f"SHA256SUMS.txt:{idx}: expected '<sha256>  <path>'")
        digest, rel_path = parts
        require(bool(HEX64_RE.match(digest)), f"SHA256SUMS.txt:{idx}: invalid hex digest {digest!r}")
        require_clean_str(rel_path, f"SHA256SUMS.txt:{idx} path")
        require(
            not rel_path.startswith(" ") and not rel_path.endswith(" ") and not rel_path.startswith("/"),
            f"SHA256SUMS.txt:{idx}: malformed path {rel_path!r}",
        )
        require(rel_path not in entries, f"SHA256SUMS.txt:{idx}: duplicate path {rel_path!r}")
        entries[rel_path] = digest
        ordered_paths.append(rel_path)

    require(ordered_paths == sorted(ordered_paths), "SHA256SUMS.txt: paths must be strictly sorted")
    return entries


def verify_release_integrity(
    repo_root: Path,
    bytes_cache: dict[str, bytes],
    *,
    allow_missing_rels: frozenset[str] = frozenset(),
    require_pillow: bool = False,
) -> dict[str, Any]:
    """
    Post-semantic release integrity audit using single-read bytes_cache:
      1. Recursive inventory scan (zero symlinks, non-regular files, surplus entries).
      2. Strict top-level .git validation when .git exists.
      3. Closed-schema .zenodo.json + ORCID ISO 7064 MOD 11-2 validation.
      4. Strict PNG structural validation on present canonical figures.
      5. SHA256SUMS.txt strict sorted format, exact file set, and digest check.
      6. Pinned IMMUTABLE_RELEASE_SHA256 check across all immutable release files.
    """
    discovered_files, has_git = scan_repo_inventory(repo_root, allow_missing_rels=allow_missing_rels)

    if has_git:
        validate_git_directory(repo_root / ".git")

    zenodo_bytes = read_cached_repo_bytes(repo_root, ".zenodo.json", bytes_cache)
    zenodo_meta = validate_zenodo_metadata(zenodo_bytes)

    manifest_bytes = read_cached_repo_bytes(repo_root, "SHA256SUMS.txt", bytes_cache)
    manifest = parse_sha256sums(manifest_bytes)

    manifest_keys = frozenset(manifest.keys())
    require(
        manifest_keys == EXPECTED_MANIFEST_FILES,
        f"SHA256SUMS.txt file set mismatch: extra={sorted(manifest_keys - EXPECTED_MANIFEST_FILES)}, "
        f"missing={sorted(EXPECTED_MANIFEST_FILES - manifest_keys)}",
    )

    verified_count = 0
    for rel_path in sorted(EXPECTED_MANIFEST_FILES):
        if rel_path in allow_missing_rels and rel_path not in discovered_files:
            continue
        raw = read_cached_repo_bytes(repo_root, rel_path, bytes_cache)
        digest = hashlib.sha256(raw).hexdigest()
        expected_manifest_digest = manifest[rel_path]
        require(
            digest == expected_manifest_digest,
            f"SHA256SUMS.txt digest mismatch for {rel_path}: actual={digest}, manifest={expected_manifest_digest}",
        )
        if rel_path in IMMUTABLE_RELEASE_SHA256:
            pinned = IMMUTABLE_RELEASE_SHA256[rel_path]
            require(
                digest == pinned,
                f"Immutable release digest mismatch for {rel_path}: actual={digest}, pinned={pinned}",
            )
        if rel_path in CANONICAL_FIGURE_META:
            fig_meta = CANONICAL_FIGURE_META[rel_path]
            validate_png_bytes(
                raw,
                expected_size=fig_meta["size"],
                expected_mode=fig_meta["mode"],
                expected_pixel_sha256=fig_meta["pixel_sha256"],
                require_pillow=require_pillow,
                label=rel_path,
            )
        verified_count += 1

    return {
        "verified_files": verified_count,
        "immutable_pinned": len(IMMUTABLE_RELEASE_SHA256),
        "has_git": has_git,
        "zenodo_title": zenodo_meta["title"],
    }


REPO_ROOT = resolve_safe_path(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    expect="dir",
    label="REPO_ROOT",
)
