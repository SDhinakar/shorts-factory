"""Procedural Studio HDRI (.hdr RGBE) generator for offline RGBELoader IBL reflections."""
import os
import numpy as np


def _float_to_rgbe(rgb):
    """Convert float32 (H, W, 3) linear RGB image into uint8 (H, W, 4) Radiance RGBE."""
    max_c = np.max(rgb, axis=2)
    out = np.zeros((rgb.shape[0], rgb.shape[1], 4), dtype=np.uint8)
    mask = max_c >= 1e-32
    mant, exp = np.frexp(max_c[mask])
    scale = (mant * 256.0 / max_c[mask])[:, None]
    vals = np.clip(rgb[mask] * scale, 0, 255).astype(np.uint8)
    out[mask, :3] = vals
    out[mask, 3] = np.clip(exp + 128, 0, 255).astype(np.uint8)
    return out


def _add_softbox(img, u_c, v_c, u_w, v_h, color_rgb, intensity, sharpness=4.0):
    """Stamp an anisotropic studio softbox light lobe in equirectangular (v, u) space."""
    h, w, _ = img.shape
    v = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    u = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    du = np.abs(u - u_c)
    du = np.minimum(du, 1.0 - du) / max(u_w, 1e-4)
    dv = np.abs(v - v_c) / max(v_h, 1e-4)
    box = np.exp(-np.power(du, sharpness) - np.power(dv, sharpness))
    img += box[:, :, None] * (np.array(color_rgb, dtype=np.float32)[None, None, :] * float(intensity))


def build_studio_hdr_image(preset_name, width=256, height=128):
    """Synthesize HDR equirectangular studio lighting tuned to one of the 4 Phase-2 visual presets."""
    v = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    u = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]
    img = np.zeros((height, width, 3), dtype=np.float32)

    if preset_name == "Cybernetic Cleanroom":
        sky = np.array([0.14, 0.24, 0.30], dtype=np.float32)
        floor = np.array([0.04, 0.08, 0.11], dtype=np.float32)
        t = np.clip(v, 0.0, 1.0)[:, :, None]
        img += sky * (1.0 - t) + floor * t
        _add_softbox(img, 0.25, 0.22, 0.14, 0.10, (0.92, 0.99, 1.00), 8.5, sharpness=5.0)
        _add_softbox(img, 0.72, 0.24, 0.12, 0.09, (0.45, 0.90, 1.00), 6.2, sharpness=5.0)
        _add_softbox(img, 0.50, 0.10, 0.22, 0.05, (0.85, 0.98, 1.00), 5.0, sharpness=6.0)
        _add_softbox(img, 0.10, 0.52, 0.03, 0.20, (0.25, 0.95, 0.85), 4.2, sharpness=4.0)
    elif preset_name == "Monochrome Blueprint":
        sky = np.array([0.09, 0.16, 0.28], dtype=np.float32)
        floor = np.array([0.03, 0.05, 0.10], dtype=np.float32)
        t = np.clip(v, 0.0, 1.0)[:, :, None]
        img += sky * (1.0 - t) + floor * t
        _add_softbox(img, 0.30, 0.20, 0.12, 0.11, (0.94, 0.97, 1.00), 9.0, sharpness=5.0)
        _add_softbox(img, 0.78, 0.32, 0.04, 0.22, (0.55, 0.85, 1.00), 6.5, sharpness=5.0)
        _add_softbox(img, 0.55, 0.12, 0.18, 0.04, (0.90, 0.95, 1.00), 4.5, sharpness=6.0)
    elif preset_name == "Macro Obsidian Studio":
        sky = np.array([0.12, 0.10, 0.09], dtype=np.float32)
        floor = np.array([0.03, 0.025, 0.02], dtype=np.float32)
        t = np.clip(v, 0.0, 1.0)[:, :, None]
        img += sky * (1.0 - t) + floor * t
        _add_softbox(img, 0.28, 0.22, 0.11, 0.10, (1.00, 0.88, 0.70), 9.5, sharpness=5.0)
        _add_softbox(img, 0.74, 0.28, 0.06, 0.16, (0.72, 0.86, 1.00), 5.2, sharpness=4.5)
        _add_softbox(img, 0.50, 0.08, 0.14, 0.04, (1.00, 0.94, 0.85), 6.0, sharpness=6.0)
    else:
        # Dark Slate Industrial (default)
        sky = np.array([0.11, 0.15, 0.20], dtype=np.float32)
        floor = np.array([0.03, 0.04, 0.05], dtype=np.float32)
        t = np.clip(v, 0.0, 1.0)[:, :, None]
        img += sky * (1.0 - t) + floor * t
        _add_softbox(img, 0.26, 0.22, 0.13, 0.10, (0.98, 0.96, 0.92), 8.8, sharpness=5.0)
        _add_softbox(img, 0.76, 0.30, 0.05, 0.18, (0.48, 0.82, 1.00), 5.8, sharpness=5.0)
        _add_softbox(img, 0.52, 0.10, 0.16, 0.04, (1.00, 0.78, 0.55), 4.6, sharpness=6.0)

    # Fine overhead specular rim ring for crisp curvature highlights on machined bevels
    rim_band = np.exp(-np.power((v - 0.16) / 0.015, 2.0)) * (0.4 + 0.6 * np.cos(u * np.pi * 4.0) ** 2)
    img += rim_band[:, :, None] * 1.1
    return img


def write_studio_hdr(out_path, preset_name="Dark Slate Industrial", width=256, height=128):
    """Write a valid Radiance flat RGBE .hdr file readable directly by Three.js RGBELoader."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img = build_studio_hdr_image(preset_name, width=width, height=height)
    rgbe = _float_to_rgbe(img)
    # Ensure pixel (0, 0) never matches the RLE magic marker (r=2, g=2) in flat RGBE mode
    if rgbe[0, 0, 0] == 2 and rgbe[0, 0, 1] == 2:
        rgbe[0, 0, 0] = 3
    header = f"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {height} +X {width}\n".encode("ascii")
    with open(out_path, "wb") as f:
        f.write(header)
        f.write(rgbe.tobytes())
    return out_path
