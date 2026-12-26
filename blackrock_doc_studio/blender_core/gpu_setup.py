"""
Headless GPU & Render Backend Configurator for Blender 4.2 LTS (`gpu_setup.py`).

Supports:
  1. Headless Linux NVIDIA EGL for Blender EEVEE (`BLENDER_EEVEE_NEXT` / `BLENDER_EEVEE`)
  2. Automatic OPTIX / CUDA GPU configuration for Blender Cycles fallback
  3. Fast JPEG/PNG frame sequence setup at 1920x1080 @ 24 FPS
"""

import json
import os
import platform
from pathlib import Path
import bpy


def ensure_linux_nvidia_egl_env() -> None:
    """Sets environment variables so headless Linux Blender binds to NVIDIA EGL when present."""
    if platform.system() == "Linux":
        os.environ.setdefault("__NV_PRIME_RENDER_OFFLOAD", "1")
        os.environ.setdefault("__GLX_VENDOR_LIBRARY_NAME", "nvidia")
        os.environ.setdefault("EGL_PLATFORM", "surfaceless")


def configure_render_session(
    prefer_engine: str = "AUTO",
    res_x: int = 1920,
    res_y: int = 1080,
    fps: int = 24,
    samples: int = 16,
    report_path: str | None = None,
) -> dict:
    ensure_linux_nvidia_egl_env()
    scene = bpy.context.scene
    avail_engines = set(
        bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
    )
    eevee_name = (
        "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in avail_engines else "BLENDER_EEVEE"
    )

    # Probe Cycles GPU devices (CUDA / OPTIX / HIP / ONEAPI / METAL)
    gpu_backend = "NONE"
    gpu_names = []
    cycles_addon = bpy.context.preferences.addons.get("cycles")
    if cycles_addon is not None:
        cprefs = cycles_addon.preferences
        # Prefer OPTIX first on NVIDIA GPUs (T4/L4/A100 RT+Tensor cores are ~2x faster than CUDA)
        order = ["OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"]
        for backend in order:
            try:
                cprefs.compute_device_type = backend
                if hasattr(cprefs, "refresh_devices"):
                    cprefs.refresh_devices()
                elif hasattr(cprefs, "get_devices"):
                    cprefs.get_devices()
                non_cpu = [d for d in cprefs.devices if d.type != "CPU"]
                if non_cpu:
                    gpu_backend = backend
                    for d in cprefs.devices:
                        d.use = d.type != "CPU"
                        if d.use:
                            gpu_names.append(d.name)
                    break
            except Exception:
                continue

    req = (os.environ.get("BLACKROCK_RENDER_ENGINE") or prefer_engine).upper()
    if req == "CYCLES":
        selected_engine = "CYCLES"
    elif req in ("EEVEE", "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        selected_engine = eevee_name
    else:
        # AUTO: Prefer EEVEE locally & when EGL is verified; allow env override on compute-only containers
        selected_engine = eevee_name

    scene.render.engine = selected_engine
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.use_freestyle = False  # Outlines handled via fast GPU inverted-hull Solidify

    if "EEVEE" in selected_engine and hasattr(scene, "eevee"):
        ee = scene.eevee
        if hasattr(ee, "taa_render_samples"):
            ee.taa_render_samples = max(4, samples)
        if hasattr(ee, "use_raytracing"):
            ee.use_raytracing = False
        if hasattr(ee, "use_gtao"):
            ee.use_gtao = False
        if hasattr(ee, "use_bloom"):
            ee.use_bloom = True
        if hasattr(ee, "use_shadows"):
            ee.use_shadows = True
    elif selected_engine == "CYCLES":
        scene.cycles.device = "GPU" if gpu_backend != "NONE" else "CPU"
        scene.cycles.samples = max(6, samples)
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.06
        scene.cycles.max_bounces = 2
        scene.cycles.diffuse_bounces = 1
        scene.cycles.glossy_bounces = 1
        scene.cycles.transmission_bounces = 0
        scene.cycles.transparent_max_bounces = 2
        scene.cycles.volume_bounces = 0
        if hasattr(scene.render, "use_persistent_data"):
            scene.render.use_persistent_data = True
        # Only enable GPU OPTIX denoiser; avoid slow CPU OpenImageDenoise on 2-vCPU Colab VMs
        if gpu_backend == "OPTIX" and hasattr(scene.cycles, "use_denoising"):
            scene.cycles.use_denoising = True
            if hasattr(scene.cycles, "denoiser"):
                try:
                    scene.cycles.denoiser = "OPTIX"
                except Exception:
                    scene.cycles.use_denoising = False
        elif hasattr(scene.cycles, "use_denoising"):
            scene.cycles.use_denoising = False

    # Crisp editorial contrast view transform
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "AgX"
        except Exception:
            pass

    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    scene.render.image_settings.color_mode = "RGB"

    telemetry = {
        "platform": platform.platform(),
        "blender_version": bpy.app.version_string,
        "selected_engine": selected_engine,
        "cycles_gpu_backend": gpu_backend,
        "gpu_devices": gpu_names,
        "resolution": [res_x, res_y],
        "fps": fps,
        "samples": samples,
    }
    if report_path:
        rp = Path(report_path)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(telemetry, indent=2), encoding="utf-8")
    return telemetry
