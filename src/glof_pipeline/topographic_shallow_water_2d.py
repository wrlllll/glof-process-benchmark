from __future__ import annotations

import math
from typing import Any

import numpy as np

from .shallow_water_2d import (
    BoundaryFunction,
    BoundaryPrimitive,
    CartesianGrid2D,
    ShallowWater2DConfig,
    ShallowWater2DSolver,
    ShallowWater2DState,
)


class TopographicShallowWater2DSolver(ShallowWater2DSolver):
    """Wet-bed well-balanced SWE solver over fixed bathymetry.

    Hydrostatic reconstruction and cell-side pressure corrections preserve a
    lake-at-rest state over nonuniform bed elevation. Dry cells, friction,
    dispersion, and moving bathymetry remain outside v0.3.
    """

    solver_id = "SWE2D_HYDROSTATIC_RECONSTRUCTION_WELL_BALANCED_WET_V0_3"

    def __init__(
        self,
        grid: CartesianGrid2D,
        bed_elevation_m: np.ndarray,
        config: ShallowWater2DConfig | None = None,
    ) -> None:
        selected_config = config or ShallowWater2DConfig()
        super().__init__(grid, selected_config)
        bed = np.asarray(bed_elevation_m, dtype=float)
        expected = (grid.ny, grid.nx)
        if bed.shape != expected:
            raise ValueError(f"bed_elevation_m shape must be {expected}, got {bed.shape}.")
        if not np.all(np.isfinite(bed)):
            raise ValueError("bed_elevation_m must contain only finite values.")
        self.bed_elevation_m = bed.copy()
        self.solver_id = (
            "SWE2D_HYDROSTATIC_RECONSTRUCTION_WELL_BALANCED_WET_V0_3"
            if selected_config.spatial_order == 1
            else "SWE2D_WELL_BALANCED_SURFACE_MUSCL_SSPRK2_WET_V0_4"
        )

    def state_from_free_surface(
        self,
        free_surface_elevation_m: np.ndarray | float,
        velocity_x_m_s: np.ndarray | float = 0.0,
        velocity_y_m_s: np.ndarray | float = 0.0,
    ) -> ShallowWater2DState:
        free_surface = np.broadcast_to(
            np.asarray(free_surface_elevation_m, dtype=float),
            self.bed_elevation_m.shape,
        )
        if not np.all(np.isfinite(free_surface)):
            raise ValueError("free_surface_elevation_m must be finite.")
        depth = free_surface - self.bed_elevation_m
        return self.state_from_primitive(
            depth,
            velocity_x_m_s=velocity_x_m_s,
            velocity_y_m_s=velocity_y_m_s,
        )

    def free_surface_elevation_m(self, state: ShallowWater2DState) -> np.ndarray:
        depth, _, _ = self.primitive(state)
        return depth + self.bed_elevation_m

    def _ghost_bed(self) -> np.ndarray:
        bed = self.bed_elevation_m
        padded = np.empty((self.grid.ny + 2, self.grid.nx + 2), dtype=float)
        padded[1:-1, 1:-1] = bed
        if self.config.boundary_x == "periodic":
            padded[1:-1, 0] = bed[:, -1]
            padded[1:-1, -1] = bed[:, 0]
        else:
            padded[1:-1, 0] = bed[:, 0]
            padded[1:-1, -1] = bed[:, -1]
        if self.config.boundary_y == "periodic":
            padded[0, :] = padded[-2, :]
            padded[-1, :] = padded[1, :]
        else:
            padded[0, :] = padded[1, :]
            padded[-1, :] = padded[-2, :]
        return padded

    def _hydrostatic_interface_fluxes(
        self,
        left: np.ndarray,
        right: np.ndarray,
        left_bed: np.ndarray,
        right_bed: np.ndarray,
        *,
        axis: int,
    ) -> tuple[np.ndarray, np.ndarray]:
        left_depth = left[..., 0]
        right_depth = right[..., 0]
        left_surface = left_depth + left_bed
        right_surface = right_depth + right_bed
        interface_bed = np.maximum(left_bed, right_bed)
        reconstructed_left_depth = left_surface - interface_bed
        reconstructed_right_depth = right_surface - interface_bed
        if (
            np.any(reconstructed_left_depth < self.config.minimum_depth_m)
            or np.any(reconstructed_right_depth < self.config.minimum_depth_m)
        ):
            raise FloatingPointError(
                "Topographic v0.3 is wet-only: hydrostatic reconstruction "
                "encountered a dry interface."
            )

        left_velocity_x = left[..., 1] / left_depth
        left_velocity_y = left[..., 2] / left_depth
        right_velocity_x = right[..., 1] / right_depth
        right_velocity_y = right[..., 2] / right_depth
        reconstructed_left = np.stack(
            [
                reconstructed_left_depth,
                reconstructed_left_depth * left_velocity_x,
                reconstructed_left_depth * left_velocity_y,
            ],
            axis=-1,
        )
        reconstructed_right = np.stack(
            [
                reconstructed_right_depth,
                reconstructed_right_depth * right_velocity_x,
                reconstructed_right_depth * right_velocity_y,
            ],
            axis=-1,
        )
        base_flux = self._rusanov_flux(
            reconstructed_left,
            reconstructed_right,
            axis=axis,
        )
        left_flux = base_flux.copy()
        right_flux = base_flux.copy()
        normal_momentum = 1 if axis == 0 else 2
        gravity_half = 0.5 * self.config.gravity_m_s2
        left_flux[..., normal_momentum] += gravity_half * (
            left_depth**2 - reconstructed_left_depth**2
        )
        right_flux[..., normal_momentum] += gravity_half * (
            right_depth**2 - reconstructed_right_depth**2
        )
        return left_flux, right_flux

    def _topographic_spatial_operator(
        self,
        conserved: np.ndarray,
        *,
        left_boundary_primitive: BoundaryPrimitive | None,
    ) -> np.ndarray:
        state_padded = self._ghost_cells(
            conserved,
            left_boundary_primitive=left_boundary_primitive,
        )
        bed_padded = self._ghost_bed()
        if self.config.spatial_order == 1:
            x_state_left = state_padded[1:-1, :-1]
            x_state_right = state_padded[1:-1, 1:]
            y_state_lower = state_padded[:-1, 1:-1]
            y_state_upper = state_padded[1:, 1:-1]
        else:
            primitive = self._surface_velocity_primitive(state_padded, bed_padded)
            slope_x, slope_y = self._limited_primitive_slopes(primitive)
            x_state_left = self._primitive_to_conserved(
                primitive[1:-1, :-1] + 0.5 * slope_x[1:-1, :-1],
                bed_padded[1:-1, :-1],
            )
            x_state_right = self._primitive_to_conserved(
                primitive[1:-1, 1:] - 0.5 * slope_x[1:-1, 1:],
                bed_padded[1:-1, 1:],
            )
            y_state_lower = self._primitive_to_conserved(
                primitive[:-1, 1:-1] + 0.5 * slope_y[:-1, 1:-1],
                bed_padded[:-1, 1:-1],
            )
            y_state_upper = self._primitive_to_conserved(
                primitive[1:, 1:-1] - 0.5 * slope_y[1:, 1:-1],
                bed_padded[1:, 1:-1],
            )
        x_left, x_right = self._hydrostatic_interface_fluxes(
            x_state_left,
            x_state_right,
            bed_padded[1:-1, :-1],
            bed_padded[1:-1, 1:],
            axis=0,
        )
        y_lower, y_upper = self._hydrostatic_interface_fluxes(
            y_state_lower,
            y_state_upper,
            bed_padded[:-1, 1:-1],
            bed_padded[1:, 1:-1],
            axis=1,
        )
        return (
            -1.0
            / self.grid.dx_m
            * (x_left[:, 1:] - x_right[:, :-1])
            - 1.0
            / self.grid.dy_m
            * (y_lower[1:] - y_upper[:-1])
        )

    def _surface_velocity_primitive(
        self,
        conserved: np.ndarray,
        bed_elevation_m: np.ndarray,
    ) -> np.ndarray:
        depth = conserved[..., 0]
        return np.stack(
            [
                depth + bed_elevation_m,
                conserved[..., 1] / depth,
                conserved[..., 2] / depth,
            ],
            axis=-1,
        )

    def _limited_primitive_slopes(
        self, primitive: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        slope_x = np.zeros_like(primitive)
        slope_x[:, 1:-1] = self._minmod(
            primitive[:, 1:-1] - primitive[:, :-2],
            primitive[:, 2:] - primitive[:, 1:-1],
        )
        slope_y = np.zeros_like(primitive)
        slope_y[1:-1] = self._minmod(
            primitive[1:-1] - primitive[:-2],
            primitive[2:] - primitive[1:-1],
        )
        if self.config.boundary_x == "periodic":
            slope_x[:, 0] = slope_x[:, -2]
            slope_x[:, -1] = slope_x[:, 1]
        elif self.config.boundary_x == "reflective":
            slope_x[:, 1] = 0.0
            slope_x[:, -2] = 0.0
        if self.config.boundary_y == "periodic":
            slope_y[0] = slope_y[-2]
            slope_y[-1] = slope_y[1]
        elif self.config.boundary_y == "reflective":
            slope_y[1] = 0.0
            slope_y[-2] = 0.0
        return slope_x, slope_y

    def _primitive_to_conserved(
        self,
        primitive: np.ndarray,
        bed_elevation_m: np.ndarray,
    ) -> np.ndarray:
        depth = primitive[..., 0] - bed_elevation_m
        if np.any(depth < self.config.minimum_depth_m):
            raise FloatingPointError(
                "Second-order free-surface reconstruction created a dry interface."
            )
        return np.stack(
            [
                depth,
                depth * primitive[..., 1],
                depth * primitive[..., 2],
            ],
            axis=-1,
        )

    def step(
        self,
        state: ShallowWater2DState,
        *,
        time_step_s: float | None = None,
        left_boundary_primitive: BoundaryPrimitive | None = None,
        left_boundary_primitive_end: BoundaryPrimitive | None = None,
    ) -> tuple[ShallowWater2DState, dict[str, float]]:
        self._validate_state(state)
        stable_step = self.stable_time_step_s(
            state,
            left_boundary_primitive=left_boundary_primitive,
        )
        if left_boundary_primitive_end is not None:
            stable_step = min(
                stable_step,
                self.stable_time_step_s(
                    state,
                    left_boundary_primitive=left_boundary_primitive_end,
                ),
            )
        selected_step = stable_step if time_step_s is None else float(time_step_s)
        if not math.isfinite(selected_step) or selected_step <= 0:
            raise ValueError("time_step_s must be finite and positive.")
        if selected_step > stable_step * (1.0 + 1.0e-12):
            raise ValueError(
                f"Requested time step {selected_step} exceeds stable step {stable_step}."
            )
        operator = self._topographic_spatial_operator(
            state.conserved,
            left_boundary_primitive=left_boundary_primitive,
        )
        first_stage = state.conserved + selected_step * operator
        self._validate_updated_conserved(first_stage)
        if self.config.spatial_order == 1:
            updated = first_stage
        else:
            end_operator = self._topographic_spatial_operator(
                first_stage,
                left_boundary_primitive=(
                    left_boundary_primitive_end
                    if left_boundary_primitive_end is not None
                    else left_boundary_primitive
                ),
            )
            updated = 0.5 * state.conserved + 0.5 * (
                first_stage + selected_step * end_operator
            )
            self._validate_updated_conserved(updated)
        next_state = ShallowWater2DState(
            conserved=updated,
            time_s=state.time_s + selected_step,
            step=state.step + 1,
        )
        diagnostic = self.diagnostics(next_state)
        diagnostic.update(
            {
                "time_step_s": selected_step,
                "stable_time_step_s_before_step": stable_step,
                "cfl_fraction": selected_step / stable_step * self.config.cfl_target,
            }
        )
        return next_state, diagnostic

    def run(
        self,
        state: ShallowWater2DState,
        *,
        end_time_s: float,
        maximum_steps: int = 1_000_000,
        left_boundary_function: BoundaryFunction | None = None,
    ) -> tuple[ShallowWater2DState, list[dict[str, float]]]:
        if not math.isfinite(end_time_s) or end_time_s <= state.time_s:
            raise ValueError("end_time_s must be finite and greater than state.time_s.")
        current = state.copy()
        history = [self.diagnostics(current)]
        while current.time_s < end_time_s:
            if current.step >= maximum_steps:
                raise RuntimeError("maximum_steps reached before end_time_s.")
            boundary = (
                left_boundary_function(current.time_s)
                if left_boundary_function is not None
                else None
            )
            stable_step = self.stable_time_step_s(
                current,
                left_boundary_primitive=boundary,
            )
            selected_step = min(stable_step, end_time_s - current.time_s)
            boundary_end = (
                left_boundary_function(current.time_s + selected_step)
                if left_boundary_function is not None
                else None
            )
            current, diagnostic = self.step(
                current,
                time_step_s=selected_step,
                left_boundary_primitive=boundary,
                left_boundary_primitive_end=boundary_end,
            )
            history.append(diagnostic)
        return current, history

    def diagnostics(self, state: ShallowWater2DState) -> dict[str, float]:
        result = super().diagnostics(state)
        free_surface = self.free_surface_elevation_m(state)
        result.update(
            {
                "minimum_bed_elevation_m": float(np.min(self.bed_elevation_m)),
                "maximum_bed_elevation_m": float(np.max(self.bed_elevation_m)),
                "minimum_free_surface_elevation_m": float(np.min(free_surface)),
                "maximum_free_surface_elevation_m": float(np.max(free_surface)),
            }
        )
        return result

    def topographic_probe(
        self,
        state: ShallowWater2DState,
        *,
        x_m: float,
        y_m: float,
    ) -> dict[str, Any]:
        sample = self.probe(state, x_m=x_m, y_m=y_m)
        x_index = int(np.argmin(np.abs(self.grid.x_centers_m - x_m)))
        y_index = int(np.argmin(np.abs(self.grid.y_centers_m - y_m)))
        bed = float(self.bed_elevation_m[y_index, x_index])
        sample["bed_elevation_m"] = bed
        sample["free_surface_elevation_m"] = sample["depth_m"] + bed
        return sample
