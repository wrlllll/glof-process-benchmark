from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from glof_pipeline.serialization import write_json  # noqa: E402
from glof_pipeline.shallow_water_2d import (  # noqa: E402
    CartesianGrid2D,
    ShallowWater2DConfig,
)
from glof_pipeline.topographic_shallow_water_2d import (  # noqa: E402
    TopographicShallowWater2DSolver,
)


OUTPUT_DIR = REPO_ROOT / "artifacts" / "solver"
REPORT_PATH = OUTPUT_DIR / "topographic_swe2d_sanity_v0.3.json"
PANEL_PATH = OUTPUT_DIR / "topographic_swe2d_sanity_v0.3.png"
VIEWER_PATH = OUTPUT_DIR / "topographic_swe2d_viewer_v0.3.html"


def _run_to_times(
    solver: TopographicShallowWater2DSolver,
    initial,
    output_times_s: np.ndarray,
) -> tuple[object, list[dict[str, float]], list[np.ndarray]]:
    state = initial.copy()
    diagnostics = [solver.diagnostics(state)]
    frames = [solver.free_surface_elevation_m(state).copy()]
    for target_time in output_times_s[1:]:
        while state.time_s < target_time:
            stable_step = solver.stable_time_step_s(state)
            selected_step = min(stable_step, float(target_time - state.time_s))
            state, diagnostic = solver.step(state, time_step_s=selected_step)
            diagnostics.append(diagnostic)
        frames.append(solver.free_surface_elevation_m(state).copy())
    return state, diagnostics, frames


def _write_panel(
    solver: TopographicShallowWater2DSolver,
    frames: list[np.ndarray],
    still_surface_m: float,
) -> None:
    extent = [
        solver.grid.x0_m,
        solver.grid.x0_m + solver.grid.nx * solver.grid.dx_m,
        solver.grid.y0_m,
        solver.grid.y0_m + solver.grid.ny * solver.grid.dy_m,
    ]
    initial_anomaly = frames[0] - still_surface_m
    final_anomaly = frames[-1] - still_surface_m
    vmax = max(float(np.max(np.abs(initial_anomaly))), float(np.max(np.abs(final_anomaly))))
    fig, axes = plt.subplots(2, 2, figsize=(11.0, 7.8), constrained_layout=True)
    bed_image = axes[0, 0].imshow(
        solver.bed_elevation_m,
        origin="lower",
        extent=extent,
        cmap="terrain",
        aspect="auto",
    )
    axes[0, 0].set_title("Fixed bathymetry z(x,y)")
    fig.colorbar(bed_image, ax=axes[0, 0], label="Bed elevation (m)")
    for ax, field, title in (
        (axes[0, 1], initial_anomaly, "Initial free-surface anomaly"),
        (axes[1, 0], final_anomaly, "Final free-surface anomaly at 1.5 s"),
    ):
        image = ax.imshow(
            field,
            origin="lower",
            extent=extent,
            cmap="RdBu_r",
            vmin=-vmax,
            vmax=vmax,
            aspect="auto",
        )
        ax.set_title(title)
        fig.colorbar(image, ax=ax, label="η − η₀ (m)")
    mid = solver.grid.ny // 2
    axes[1, 1].plot(
        solver.grid.x_centers_m,
        solver.bed_elevation_m[mid],
        color="#6b4f2a",
        linewidth=2.0,
        label="Bed",
    )
    axes[1, 1].plot(
        solver.grid.x_centers_m,
        frames[0][mid],
        color="#0072b2",
        linewidth=1.8,
        label="Initial η",
    )
    axes[1, 1].plot(
        solver.grid.x_centers_m,
        frames[-1][mid],
        color="#d55e00",
        linewidth=1.8,
        label="Final η",
    )
    axes[1, 1].set_title("Centerline bed and free surface")
    axes[1, 1].set_xlabel("x (m)")
    axes[1, 1].set_ylabel("Elevation (m)")
    axes[1, 1].grid(True, alpha=0.2)
    axes[1, 1].legend(frameon=False)
    for ax in axes.flat[:3]:
        ax.set_xlabel("x (m)")
        ax.set_ylabel("y (m)")
    fig.suptitle(
        "Well-balanced topographic SWE2D v0.3 — numerical sanity field",
        fontsize=14,
    )
    fig.savefig(PANEL_PATH, dpi=180, metadata={"Software": "glof-process-benchmark"})
    plt.close(fig)


def _write_viewer(
    solver: TopographicShallowWater2DSolver,
    frames: list[np.ndarray],
    output_times_s: np.ndarray,
    still_surface_m: float,
) -> None:
    stride = 2
    bed = solver.bed_elevation_m[::stride, ::stride]
    anomalies = [(frame - still_surface_m)[::stride, ::stride] for frame in frames]
    payload = {
        "nx": int(bed.shape[1]),
        "ny": int(bed.shape[0]),
        "times": [float(value) for value in output_times_s],
        "bed": bed.tolist(),
        "anomalies": [frame.tolist() for frame in anomalies],
        "maximum_absolute_anomaly_m": float(
            max(np.max(np.abs(frame)) for frame in anomalies)
        ),
    }
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    html = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>Topographic SWE2D v0.3</title>
<style>
body{{font-family:system-ui,sans-serif;margin:0;background:#f4f6f8;color:#17202a}}
main{{max-width:1180px;margin:auto;padding:24px}}h1{{margin:0 0 8px}}.note{{color:#59636e}}
.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:16px 0}}
.card{{background:white;border-radius:10px;padding:12px;box-shadow:0 1px 5px #0002}}
.plots{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}canvas{{width:100%;background:white;border-radius:10px;image-rendering:pixelated;box-shadow:0 1px 5px #0002}}
.controls{{display:flex;gap:12px;align-items:center;margin:16px 0}}input[type=range]{{flex:1}}
button{{padding:8px 16px}}@media(max-width:800px){{.plots,.cards{{grid-template-columns:1fr}}}}
</style></head><body><main>
<h1>带地形二维浅水传播 v0.3</h1>
<div class="note">真实求解网格的数值自检：平底以外的固定 bathymetry、湿床、无摩阻；不是自然湖泊验证。</div>
<div class="cards"><div class="card"><b id="time">t = 0.00 s</b><br>自由水面扰动</div><div class="card"><b>静水保持已通过</b><br>恒定 η 覆盖起伏湖底</div><div class="card"><b>帧级来源</b><br>SWE2D hydrostatic reconstruction v0.3</div></div>
<div class="controls"><button id="play">▶ 播放</button><input id="slider" type="range" min="0" max="{len(frames)-1}" value="0"><span id="frame">1/{len(frames)}</span></div>
<div class="plots"><div><h3>固定湖底高程</h3><canvas id="bed" width="560" height="300"></canvas></div><div><h3>自由水面扰动 η−η₀</h3><canvas id="wave" width="560" height="300"></canvas></div></div>
<p class="note">颜色范围在全部帧上固定；显示网格按2×2抽样，数值计算使用完整120×60网格。该动画展示的是求解场，不是美术插值。</p>
<script>const D={data};let i=0,timer=null;
function color(v,lo,hi,mode){{let q=Math.max(0,Math.min(1,(v-lo)/(hi-lo)));if(mode==='bed'){{let r=40+170*q,g=75+140*q,b=110-60*q;return `rgb(${{r|0}},${{g|0}},${{b|0}})`}}let a=2*Math.abs(q-.5);return q<.5?`rgb(${{(245*(1-a)+40*a)|0}},${{(245*(1-a)+90*a)|0}},${{(245*(1-a)+200*a)|0}})`:`rgb(${{(245*(1-a)+200*a)|0}},${{(245*(1-a)+55*a)|0}},${{(245*(1-a)+45*a)|0}})`}}
function draw(canvas,A,lo,hi,mode){{const c=canvas.getContext('2d'),w=canvas.width/D.nx,h=canvas.height/D.ny;c.clearRect(0,0,canvas.width,canvas.height);for(let y=0;y<D.ny;y++)for(let x=0;x<D.nx;x++){{c.fillStyle=color(A[y][x],lo,hi,mode);c.fillRect(x*w,canvas.height-(y+1)*h,w+.5,h+.5)}}}}
const flat=D.bed.flat(),bmin=Math.min(...flat),bmax=Math.max(...flat),v=D.maximum_absolute_anomaly_m;
function update(){{draw(document.getElementById('bed'),D.bed,bmin,bmax,'bed');draw(document.getElementById('wave'),D.anomalies[i],-v,v,'wave');document.getElementById('time').textContent=`t = ${{D.times[i].toFixed(2)}} s`;document.getElementById('frame').textContent=`${{i+1}}/${{D.times.length}}`;document.getElementById('slider').value=i}}
document.getElementById('slider').oninput=e=>{{i=+e.target.value;update()}};document.getElementById('play').onclick=()=>{{if(timer){{clearInterval(timer);timer=null;document.getElementById('play').textContent='▶ 播放'}}else{{document.getElementById('play').textContent='❚❚ 暂停';timer=setInterval(()=>{{i=(i+1)%D.times.length;update()}},100)}}}};update();</script>
</main></body></html>"""
    VIEWER_PATH.write_text(html, encoding="utf-8")


def main() -> int:
    grid = CartesianGrid2D(nx=120, ny=60, dx_m=0.05, dy_m=0.05)
    x = grid.x_centers_m[None, :]
    y = grid.y_centers_m[:, None]
    bed = (
        0.20 * np.exp(-((x - 3.2) ** 2 + (y - 1.5) ** 2) / 0.75)
        + 0.06 * np.exp(-((x - 4.8) ** 2) / 0.18)
    )
    config = ShallowWater2DConfig(
        cfl_target=0.35,
        boundary_x="periodic",
        boundary_y="periodic",
    )
    solver = TopographicShallowWater2DSolver(grid, bed, config)
    still_surface_m = 0.80

    rest_initial = solver.state_from_free_surface(still_surface_m)
    rest_final, rest_history = solver.run(rest_initial, end_time_s=1.0)
    rest_surface = solver.free_surface_elevation_m(rest_final)
    _, rest_u, rest_v = solver.primitive(rest_final)
    rest_surface_error = float(np.max(np.abs(rest_surface - still_surface_m)))
    rest_speed = float(np.max(np.sqrt(rest_u**2 + rest_v**2)))

    perturbation = 0.035 * np.exp(
        -((x - 1.7) ** 2) / 0.14 - ((y - 1.15) ** 2) / 0.10
    )
    dynamic_initial = solver.state_from_free_surface(still_surface_m + perturbation)
    initial_volume = solver.diagnostics(dynamic_initial)["water_volume_m3"]
    output_times = np.linspace(0.0, 1.5, 31)
    dynamic_final, dynamic_history, frames = _run_to_times(
        solver, dynamic_initial, output_times
    )
    final_volume = solver.diagnostics(dynamic_final)["water_volume_m3"]
    mass_residual = (final_volume - initial_volume) / initial_volume
    maximum_cfl = max(
        item.get("cfl_fraction", 0.0) for item in dynamic_history
    )
    minimum_depth = min(item["minimum_depth_m"] for item in dynamic_history)
    checks = {
        "lake_at_rest_surface_error_below_1e_12": rest_surface_error <= 1.0e-12,
        "lake_at_rest_speed_below_1e_12": rest_speed <= 1.0e-12,
        "dynamic_periodic_mass_residual_below_1e_12": abs(mass_residual)
        <= 1.0e-12,
        "all_cfl_values_within_target": maximum_cfl
        <= config.cfl_target * (1.0 + 1.0e-12),
        "depth_remained_positive": minimum_depth >= config.minimum_depth_m,
        "dynamic_state_evolved": solver.state_sha256(dynamic_initial)
        != solver.state_sha256(dynamic_final),
        "all_output_frames_present": len(frames) == len(output_times),
    }
    report = {
        "schema_version": "0.3",
        "solver_id": solver.solver_id,
        "semantics": (
            "well_balanced_wet_topographic_2d_shallow_water_numerical_sanity_not_physical_validation"
        ),
        "grid": {
            "nx": grid.nx,
            "ny": grid.ny,
            "dx_m": grid.dx_m,
            "dy_m": grid.dy_m,
        },
        "bathymetry": {
            "minimum_m": float(np.min(bed)),
            "maximum_m": float(np.max(bed)),
            "type": "deterministic_synthetic_two_dimensional_hills",
        },
        "lake_at_rest": {
            "step_count": rest_final.step,
            "maximum_free_surface_error_m": rest_surface_error,
            "maximum_speed_m_s": rest_speed,
        },
        "dynamic_wave": {
            "step_count": dynamic_final.step,
            "frame_count": len(frames),
            "initial_volume_m3": initial_volume,
            "final_volume_m3": final_volume,
            "relative_mass_residual": mass_residual,
            "maximum_cfl_fraction": maximum_cfl,
            "minimum_depth_m": minimum_depth,
            "initial_state_sha256": solver.state_sha256(dynamic_initial),
            "final_state_sha256": solver.state_sha256(dynamic_final),
        },
        "quality_checks": checks,
        "all_quality_checks_passed": all(checks.values()),
        "outputs": {
            "static_panel": str(PANEL_PATH.relative_to(REPO_ROOT)),
            "interactive_viewer": str(VIEWER_PATH.relative_to(REPO_ROOT)),
        },
        "claim_boundary": {
            "software_verification": True,
            "well_balanced_lake_at_rest_verified": True,
            "physical_experiment_validation": False,
            "real_bathymetry_used": False,
            "dry_bed_supported": False,
            "friction_supported": False,
            "second_order_topographic_reconstruction_supported": False,
        },
    }
    write_json(REPORT_PATH, report)
    _write_panel(solver, frames, still_surface_m)
    _write_viewer(solver, frames, output_times, still_surface_m)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_quality_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
