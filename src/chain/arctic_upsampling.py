"""Arctic 2026 (beta 04) spectral upsampling for the installed spektrafilm runtime, switchable per bake.

The installed spektrafilm (main, June 2026) only has Hanatos 2025. Andrea Volpato publishes the
Arctic table and its reflectance path in spektrafilm's `experimental` branch (commit 28bf883):
  src/spektrafilm/data/luts/spectral_upsampling/arctic2026beta04_reflectance_xy_tc.{npy,toml}
  utils/spectral_upsampling.py: compute_reflectance_tc_lut / rgb_to_raw_reflectance (GPL-3.0)
Table data: CC BY-SA 4.0, (c) Andrea Volpato / spektrafilm. Copy the .npy/.toml into the installed
package's data/luts/spectral_upsampling folder (done 2026-11-14).

This ports that path (same maths: reflectance relit by the film's reference illuminant, integrated
against the sensitivity, per-channel neutral normalisation, chromaticity projected under the
table's scene illuminant D65) and adds one thing: a per-channel scale so 18% grey gets exactly the
raw Hanatos 2025 gives it. Exposure, grey balance, neutral print filters and print timing then stay
identical, and the comparison shows only how colours differ.

usage (inside the helper):  import arctic_upsampling as A; A.install(); A.METHOD = "arctic2026beta04"
Scene light: A.SCENE_LIGHT = "D65" | "A" | "BB3200" | ... lights the scene with another illuminant while the film
stays balanced for its own (tungsten film in daylight = blue). Exposure is metered on green; None = balanced.
"""
import importlib.resources, tomllib
import numpy as np
from opt_einsum import contract
import spektrafilm.runtime.stages.filming as filming
from spektrafilm.utils import spectral_upsampling as su
from spektrafilm.utils.fast_interp_lut import apply_lut_cubic_2d
from spektrafilm.model.illuminants import standard_illuminant

METHOD = "hanatos2025"            # or "arctic2026beta04", "mallett2019", "hanatos2026" (our build from vkdt's 2026 tool)
SCENE_LIGHT = None                # None = the film's own reference illuminant (balanced); else e.g. "D65", "A", "BB3200"
BALANCE = "cat"                   # Hanatos: "d65" = footage white kept, balance in the film's layers; "cat" = old CAT16 shift
GAMUT = None                      # input gamut-compression spec, captured from the runtime's LUT service
_PKG = "spektrafilm.data.luts.spectral_upsampling"
_ORIG = su.rgb_to_raw_hanatos2025
_SPECTRA, _LUTS = {}, {}


def descriptor(identifier):
    for e in importlib.resources.files(_PKG).iterdir():
        if e.name.endswith(".toml"):
            d = tomllib.loads(e.read_text())
            if d.get("identifier") == identifier: return d
    raise KeyError(identifier)


def spectra(identifier):
    if identifier not in _SPECTRA:
        d = descriptor(identifier)
        with importlib.resources.files(_PKG).joinpath(d["file"]).open("rb") as f:
            _SPECTRA[identifier] = np.double(np.load(f, allow_pickle=False))
    return _SPECTRA[identifier]


def reflectance_tc_lut(identifier, sensitivity, reference_illuminant, norm_illuminant=None):
    """As compute_reflectance_tc_lut (experimental branch). Reflectances are lit by reference_illuminant and
    normalised by a neutral under norm_illuminant (default: the same light, i.e. a balanced film)."""
    norm_illuminant = norm_illuminant or reference_illuminant
    key = (identifier, reference_illuminant, norm_illuminant, sensitivity.tobytes(), repr(GAMUT))
    if key not in _LUTS:
        lut = spectra(identifier); E = standard_illuminant(reference_illuminant)[:]; En = standard_illuminant(norm_illuminant)[:]
        raw = contract("ijl,lm->ijm", lut * E[None, None, :], sensitivity)
        white_tc = su._tri2quad(su._illuminant_to_xy(descriptor(identifier)["reflectance"]["scene_illuminant"]))
        neutral = apply_lut_cubic_2d(lut, np.asarray(white_tc).reshape(1, 1, 2))[0, 0]
        raw = raw / np.einsum("l,lm->m", neutral * En, sensitivity)
        if GAMUT is not None and getattr(GAMUT, "active", False):   # as the experimental branch: remap around the SCENE white
            from spektrafilm.utils.gamut_compression import remap_tc_lut_for_compression
            raw = remap_tc_lut_for_compression(raw, su._illuminant_to_xy(descriptor(identifier)["reflectance"]["scene_illuminant"]), GAMUT)
        if len(_LUTS) > 64: _LUTS.clear()
        _LUTS[key] = raw
    return _LUTS[key]


_H26 = {}


def hanatos2026_tc_lut(sensitivity, reference_illuminant):
    """Hanatos 2026 (vkdt): raw-exposure table from the spectra table built by tools/build_hanatos2026.py, treated as
    emission spectra like Hanatos 2025 (no window / surface adaptation: those profile fits were made for the 2025 table).
    NOTE 2026-12-18: that table is in fact a reflectance table for D65 (T x D65 has the cell's chromaticity), so this
    reading is wrong; nothing in this repository uses it any more (chain.py and render_photos.py read the table as
    reflectance). Kept unchanged as a copy of the project helper."""
    key = (sensitivity.tobytes(), reference_illuminant, repr(GAMUT))
    if key not in _H26:
        if "hanatos2026" not in _SPECTRA:
            with importlib.resources.files(_PKG).joinpath("hanatos2026vkdt_irradiance_xy_tc.npy").open("rb") as f:
                _SPECTRA["hanatos2026"] = np.double(np.load(f, allow_pickle=False))
        raw = contract("ijl,lm->ijm", _SPECTRA["hanatos2026"], sensitivity)
        if GAMUT is not None and getattr(GAMUT, "active", False):
            from spektrafilm.utils.gamut_compression import remap_tc_lut_for_compression
            raw = remap_tc_lut_for_compression(raw, su._illuminant_to_xy(reference_illuminant), GAMUT)
        if len(_H26) > 64: _H26.clear()
        _H26[key] = raw
    return _H26[key]


def _h26(rgb, sensitivity, color_space, apply_cctf_decoding, light, film_light, tc_lut):
    """Hanatos 2026 with 18 % grey matched, per channel, to what Hanatos 2025 gives under the film's own light (as for
    Arctic): exposure, grey balance, print filters and timing stay the same, only colours differ."""
    raw = _ORIG(rgb, sensitivity, color_space=color_space, apply_cctf_decoding=apply_cctf_decoding, reference_illuminant=light,
                tc_lut=hanatos2026_tc_lut(sensitivity, light))
    grey = np.full((1, 1, 3), 0.184)
    h = _ORIG(grey, sensitivity, color_space=color_space, apply_cctf_decoding=False, reference_illuminant=film_light, tc_lut=tc_lut)
    a = _ORIG(grey, sensitivity, color_space=color_space, apply_cctf_decoding=False, reference_illuminant=film_light,
              tc_lut=hanatos2026_tc_lut(sensitivity, film_light))
    return raw * (h.reshape(-1, h.shape[-1])[0] / np.fmax(a.reshape(-1, a.shape[-1])[0], 1e-12))


def _raw(rgb, sensitivity, color_space, apply_cctf_decoding, light, film_light, tc_lut):
    """Raw exposures with the scene lit by `light`, the film normalised to its own `film_light`."""
    if METHOD == "hanatos2025":   # emission spectra: the light only sets the chromaticity white maps to
        return _ORIG(rgb, sensitivity, color_space=color_space, apply_cctf_decoding=apply_cctf_decoding,
                     reference_illuminant=light, tc_lut=tc_lut)
    if METHOD == "hanatos2026": return _h26(rgb, sensitivity, color_space, apply_cctf_decoding, light, film_light, tc_lut)
    scene = descriptor(METHOD)["reflectance"]["scene_illuminant"]
    lut = reflectance_tc_lut(METHOD, sensitivity, light, film_light)
    tc, b = su._rgb_to_tc_b(rgb, color_space=color_space, apply_cctf_decoding=apply_cctf_decoding, reference_illuminant=scene)
    raw = apply_lut_cubic_2d(lut, tc) * b[..., None]
    # exposure + neutral match under the film's own light: 18% grey -> same raw as Hanatos 2025 in every channel
    grey = np.full((1, 1, 3), 0.184)
    h = _ORIG(grey, sensitivity, color_space=color_space, apply_cctf_decoding=False, reference_illuminant=film_light, tc_lut=tc_lut)
    tg, bg = su._rgb_to_tc_b(grey, color_space=color_space, apply_cctf_decoding=False, reference_illuminant=scene)
    a = apply_lut_cubic_2d(reflectance_tc_lut(METHOD, sensitivity, film_light), tg) * bg[..., None]
    k = h.reshape(-1, h.shape[-1])[0] / np.fmax(a.reshape(-1, a.shape[-1])[0], 1e-12)   # per channel: grey identical
    return raw * k


FILTER_STOPS = None    # 2026-11-24 Conversion filter: the sheet's exposure factor for the camera filter, in stops, used in place
                       # of the factor metered on green (the photographer rates the film at the sheet's filtered index)
LATITUDE = None        # 2026-11-24 Latitude limit: (low, high) in stops from 18 % grey's exposure; each layer's exposure is
                       # held inside it (a smooth knee half a stop wide at each end), so the film's toe and shoulder end there
CAMERA_FILTER = None   # transmittance (0..1) on the film's wavelengths: a filter on the lens (e.g. Wratten 12 for Aerochrome)
INFRARED = None        # {"layer": 0, "c": ratio, "foliage": 4.0}: an infrared-sensitive layer fed by an infrared ESTIMATE


NIR_BASE = "luminance"   # "red": tools/aerochrome_test.py / camera_filters.json infrared "base"


def nir_estimate(rgb, foliage=4.0):
    """Near-infrared reflectance relative to the visible (1 = as bright in infrared as its luminance), estimated from
    linear DaVinci Wide Gamut RGB: green vegetation reflects strongly (the red edge), blue sky / water little, everything
    else about as much as it reflects visible light (greys, skin, stone, dry materials). An estimate, not a measurement."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    Y = np.fmax(0.2742 * r + 0.8738 * g - 0.1480 * b, 0.0)
    def sstep(a, c, x): u = np.clip((x - a) / (c - a), 0, 1); return u * u * (3 - 2 * u)
    veg = sstep(0.04, 0.30, (g - np.fmax(r, b)) / np.fmax(g, 1e-6)) * sstep(0.0, 0.15, (g - b) / np.fmax(g, 1e-6))
    blue = sstep(0.05, 0.45, (b - np.fmax(r, g)) / np.fmax(b, 1e-6))
    if NIR_BASE == "slope":
        # 2026-11-21: fitted to the 14 material spectra of tools/aerochrome_reference.py (camera RGB = DWG linear under
        # D65 vs their true 700-900 nm reflectance / Y). Away from vegetation the spectrum carries on past red with the
        # green->red slope (skin, straw, red paint bright; sky / water ~0.2 Y); vegetation (green in DWG, gated tighter
        # than above: foliage is only ~12-16 % greener than its red there) = Y x foliage. Misses what RGB cannot know
        # (indigo denim 7 Y, dark skin 3 Y).
        vg = sstep(0.03, 0.11, (g - np.fmax(r, b)) / np.fmax(g, 1e-6)) * sstep(0.1, 0.3, (g - b) / np.fmax(g, 1e-6))
        base = np.clip(r + 2.0 * (r - g), 0.2 * Y, 4.0 * Y)
        return base * (1.0 - vg) + Y * foliage * vg
    if NIR_BASE == "red":
        # 2026-11-20: away from vegetation a surface's near infrared follows its RED reflectance (smooth spectra carry
        # on past 700 nm): skin bright, blue sky / water dark (Rayleigh), greys as their luminance; vegetation = its
        # luminance x foliage (the red edge: NIR ~ 4x green reflectance).
        return np.fmax(r, 0.0) * (1.0 - veg) + Y * foliage * veg
    return Y * (1.0 + (foliage - 1.0) * veg) * (1.0 - 0.6 * blue)


def _base(rgb, sensitivity, color_space, apply_cctf_decoding, reference_illuminant, tc_lut=None):
    """The emission-spectra upsampler behind the D65 balance: Hanatos 2025 (spektrafilm default) or, for Alchemy Film X,
    Mallett 2019 (spektrafilm's sRGB basis spectra: smooth, but colours outside sRGB come out clipped / negative)."""
    if METHOD == "mallett2019":
        return su.rgb_to_raw_mallett2019(rgb, sensitivity, color_space=color_space, apply_cctf_decoding=apply_cctf_decoding,
                                         reference_illuminant=reference_illuminant)
    return _ORIG(rgb, sensitivity, color_space=color_space, apply_cctf_decoding=apply_cctf_decoding,
                 reference_illuminant=reference_illuminant, tc_lut=tc_lut)


def _knee(x, lo, hi, w=0.5):
    """x held inside [lo, hi]: unchanged up to w before each end, flat from w beyond it, a parabola between (smooth)."""
    y = np.where(x > hi - w, np.where(x < hi + w, x - (x - hi + w) ** 2 / (4 * w), hi), x)
    return np.where(y < lo + w, np.where(y > lo - w, y + (lo + w - y) ** 2 / (4 * w), lo), y)


def _rgb_to_raw(rgb, sensitivity, color_space, apply_cctf_decoding, reference_illuminant, tc_lut=None):
    if LATITUDE is not None:
        lat = LATITUDE; globals()["LATITUDE"] = None
        try:
            raw = _rgb_to_raw(rgb, sensitivity, color_space, apply_cctf_decoding, reference_illuminant, tc_lut)
            g = _rgb_to_raw(np.full((1, 1, 3), 0.184), sensitivity, color_space, False, reference_illuminant, tc_lut).reshape(-1)
        finally:
            globals()["LATITUDE"] = lat
        g = np.fmax(g, 1e-12); x = np.log2(np.fmax(np.asarray(raw, float), 1e-30) / g)
        return g * 2.0 ** _knee(x, float(lat[0]), float(lat[1]))
    sensitivity = np.asarray(sensitivity, float)
    if CAMERA_FILTER is not None or INFRARED is not None:
        T = np.ones((sensitivity.shape[0], 1)) if CAMERA_FILTER is None else np.asarray(CAMERA_FILTER, float).reshape(-1, 1)
        saved = (CAMERA_FILTER, INFRARED)
        try:
            globals()["CAMERA_FILTER"] = None; globals()["INFRARED"] = None
            grey = np.full((1, 1, 3), 0.184)
            # the stage's tc_lut was built from the UNFILTERED sensitivity: build the conversion from the filtered one
            # (tc_lut=None: spektrafilm's on-the-fly table); probes use the same route
            g0 = _rgb_to_raw(grey, sensitivity, color_space, False, reference_illuminant, None).reshape(-1)
            g1 = _rgb_to_raw(grey, sensitivity * T, color_space, False, reference_illuminant, None).reshape(-1)
            raw = _rgb_to_raw(rgb, sensitivity * T, color_space, apply_cctf_decoding, reference_illuminant, None)
        finally:
            globals()["CAMERA_FILTER"], globals()["INFRARED"] = saved
        if INFRARED is None:   # filter only: exposure compensated on green (filter factor), as a photographer meters
            if FILTER_STOPS is not None: return raw * 2.0 ** float(FILTER_STOPS)   # the sheet's factor (Conversion filter)
            return raw * min(g0[1] / max(g1[1], 1e-12), 1024.0)   # (at most 10 stops: an infrared-only filter on a visible film stays black)
        L, c, fol = int(INFRARED["layer"]), float(INFRARED["c"]), float(INFRARED.get("foliage", 4.0))
        if "base" in INFRARED: globals()["NIR_BASE"] = INFRARED["base"]
        lin = np.asarray(rgb, float)
        nir = nir_estimate(lin, fol) / 0.184 * g0[L] * c          # the layer's red-edge / infrared exposure, grey = g0 * c
        raw = np.array(raw, copy=True); raw[..., L] = raw[..., L] + nir
        if INFRARED.get("balance") == "grey":
            # 2026-11-20: each layer scaled so 18 % grey -- with its own infrared (nir_estimate of grey = its luminance)
            # behind the filter -- gets the raw the profile was built for (g0): grey renders neutral, as the film is
            # meant to with its #12 filter; foliage (red edge) then over-exposes the infrared layer only.
            gn = np.array(g1, float); gn[L] += float(nir_estimate(np.full((1, 1, 3), 0.184), fol).reshape(-1)[0]) / 0.184 * g0[L] * c
            return raw * (np.asarray(g0, float) / np.fmax(gn, 1e-12))
        return raw * (g0[1] / max(g1[1], 1e-12))   # filter factor metered on green; the layers keep the sheet's balance
    light = SCENE_LIGHT or reference_illuminant
    if METHOD in ("hanatos2025", "mallett2019") and BALANCE == "d65":
        # White balance in the film's own layers (user 2026-11-17): the footage keeps its D65 white (no CAT16 shift
        # of every colour toward the film's illuminant, which pushed tungsten films' colours to the edge of the
        # Hanatos table), each layer is scaled so 18% grey gets the raw it gets under the film's own light, and a
        # mismatched light adds the layers' own grey cast (light vs own light), exposure metered on green.
        grey = np.full((1, 1, 3), 0.184)
        g = lambda L: _base(grey, sensitivity, color_space=color_space, apply_cctf_decoding=False,
                            reference_illuminant=L, tc_lut=tc_lut).reshape(-1)
        gref = g(reference_illuminant)
        k = gref / np.fmax(g("D65"), 1e-12)
        if light != reference_illuminant:
            c = g(light) / np.fmax(gref, 1e-12); k = k * c / max(c[1], 1e-12)
        raw = _base(rgb, sensitivity, color_space=color_space, apply_cctf_decoding=apply_cctf_decoding,
                    reference_illuminant="D65", tc_lut=tc_lut)
        return raw * k
    if METHOD == "mallett2019":
        return _base(rgb, sensitivity, color_space=color_space, apply_cctf_decoding=apply_cctf_decoding, reference_illuminant=light, tc_lut=tc_lut)
    raw = _raw(rgb, sensitivity, color_space, apply_cctf_decoding, light, reference_illuminant, tc_lut)
    if light != reference_illuminant:   # mismatched light: meter on green (exposure kept), the cast stays
        grey = np.full((1, 1, 3), 0.184)
        gs = _raw(grey, sensitivity, color_space, False, light, reference_illuminant, tc_lut).reshape(-1)
        gf = _raw(grey, sensitivity, color_space, False, reference_illuminant, reference_illuminant, tc_lut).reshape(-1)
        raw = raw * (gf[1] / max(gs[1], 1e-12))
    return raw


def _sk_patch():
    """X 1.72: "SK<K>" illuminants for the Scene light (K) slider -- Planck below 3500 K, CIE daylight (D series at that
    CCT) above 4500 K, the two blended linearly between, normalised like spektrafilm's standard_illuminant. Patched into
    every module that imported standard_illuminant by name; other names pass through unchanged."""
    import importlib, colour
    import spektrafilm.model.illuminants as IL
    if getattr(IL.standard_illuminant, "_sk", False): return
    orig = IL.standard_illuminant
    from spektrafilm.config import SPECTRAL_SHAPE
    def sk(type='D65', return_class=False):
        if not (isinstance(type, str) and type[:2] == "SK" and type[2:].isdigit()): return orig(type, return_class)
        K = float(type[2:]); wl = SPECTRAL_SHAPE.wavelengths
        bb = colour.colorimetry.blackbody_spectral_radiance(wl * 1e-9, K); bb = bb / bb.mean()
        def dser(k):
            xy = colour.temperature.CCT_to_xy_CIE_D(max(k, 4000.0) * 1.4388 / 1.4380)
            d = colour.sd_CIE_illuminant_D_series(xy).copy().align(SPECTRAL_SHAPE).values; return d / d.mean()
        w = np.clip((K - 3500.0) / 1000.0, 0.0, 1.0)
        v = bb if w <= 0 else dser(K) if w >= 1 else (1 - w) * bb + w * dser(K)
        sd = colour.SpectralDistribution(v / (np.sum(v) / np.size(wl)), domain=SPECTRAL_SHAPE); sd.name = type
        return sd if return_class else sd[:]
    sk._sk = True; IL.standard_illuminant = sk
    for mod in ("spektrafilm.runtime.stages.filming", "spektrafilm.runtime.stages.scanning", "spektrafilm.runtime.stages.printing",
                "spektrafilm.utils.spectral_upsampling", "spektrafilm.model.color_filters"):
        try:
            mm = importlib.import_module(mod)
            if hasattr(mm, "standard_illuminant"): mm.standard_illuminant = sk
        except Exception: pass
    globals()["standard_illuminant"] = sk


def install():
    global GAMUT
    _sk_patch()
    filming.rgb_to_raw_hanatos2025 = _rgb_to_raw   # the filming stage calls this name
    from spektrafilm.runtime.services import spectral_lut_compute as slc
    cls = next(c for c in vars(slc).values() if isinstance(c, type) and hasattr(c, "set_input_gamut_compress"))
    if not getattr(cls.set_input_gamut_compress, "_arctic", False):
        orig = cls.set_input_gamut_compress
        def setter(self, spec):
            global GAMUT
            GAMUT = spec
            return orig(self, spec)
        setter._arctic = True
        cls.set_input_gamut_compress = setter
