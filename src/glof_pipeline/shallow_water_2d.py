from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Any, Callable, Literal

import numpy as np


BoundaryType = Literal["periodic", "reflective", "transmissive"]
SpatialOrder = Literal[1, 2]
BoundaryPrimitive = tuple[float, float, float]
BoundaryFunction = Callable[[float], BoundaryPrimitive]


@dataclass(frozen=True, slots=True)
class CartesianGrid2D:
    nx: int
    ny: int
    dx_m: float
    dy_m: float
    x0_m: float = 0.0
    y0_m: float = 0.0

    def __post_init__(self) -> None:
        if self.nx < 2 or self.ny < 2:
            raise ValueError("CartesianGrid2D requires nx >= 2 and ny >= 2.")
        if not math.isfinite(self.dx_m) or self.dx_m <= 0:
            raise ValueError("dx_m must be finite and positive.")
        if not math.isfinite(self.dy_m) or self.dy_m <= 0:
            raise ValueError("dy_m must be finite and positive.")

    @property
    def cell_area_m2(self) -> float:
        return self.dx_m * self.dy_m

    @property
    def x_centers_m(self) -> np.ndarray:
        return self.x0_m + (np.arange(self.nx, dtype=float) + 0.5) * self.dx_m

    @property
    def y_centers_m(self) -> np.ndarray:
        return self.y0_m + (np.arange(self.ny, dtype=float) + 0.5) * self.dy_m


@dataclass(frozen=True, slots=True)
class ShallowWater2DConfig:
    gravity_m_s2: float = 9.81
    cfl_target: float = 0.35
    minimum_depth_m: float = 1.0e-6
    boundary_x: BoundaryType = "transmissive"
    boundary_y: BoundaryType = "reflective"
    spatial_order: SpatialOrder = 1

    def __post_init__(self) -> None:
        if not math.isfinite(self.gravity_m_s2) or self.gravity_m_s2 <= 0:
            raise ValueError("gravity_m_s2 must be finite and positive.")
        if not math.isfinite(self.cfl_target) or not 0 < self.cfl_target <= 0.45:
            raise ValueError("cfl_target must be in (0, 0.45].")
        if not math.isfinite(self.minimum_depth_m) or self.minimum_depth_m <= 0:
            raise ValueError("minimum_depth_m must be finite and positive.")
        allowed = {"periodic", "reflective", "transmissive"}
        if self.boundary_x not in allowed or self.boundary_y not in allowed:
            raise ValueError(f"Boundary types must be one of {sorted(allowed)}.")
        if self.spatial_order not in {1, 2}:
            raise ValueError("spatial_order must be 1 or 2.")


@dataclass(slots=True)
class ShallowWater2DState:
    conserved: np.ndarray
    time_s: float = 0.0
    step: int = 0

    def copy(self) -> "ShallowWater2DState":
        return ShallowWater2DState(
            conserved=self.conserved.copy(),
            time_s=float(self.time_s),
            step=int(self.step),
        )


class ShallowWater2DSolver:
    """First-order finite-volume solver for the wet, flat-bed 2D SWE.

    The implementation is deliberately small and auditable. It uses a local
    Lax-Friedrichs (Rusanov) interface flux and does not yet include dry cells,
    bathymetric source terms, friction, dispersion, or erosion feedback.
    """

    solver_id = "SWE2D_RUSANOV_FLAT_WET_V0_1"

    def __init__(
        self,
        grid: CartesianGrid2D,
        config: ShallowWater2DConfig | None = None,
    ) -> None:
        self.grid = grid
        self.config = config or ShallowWater2DConfig()
        if self.config.spatial_order == 2:
            self.solver_id = "SWE2D_MUSCL_SSPRK2_RUSANOV_FLAT_WET_V0_2"

    def state_from_primitive(
        self,
        depth_m: np.ndarray | float,
        velocity_x_m_s: np.ndarray | float = 0.0,
        velocity_y_m_s: np.ndarray | float = 0.0,
    ) -> ShallowWater2DState:
        shape = (self.grid.ny, self.grid.nx)
        depth = np.broadcast_to(np.asarray(depth_m, dtype=float), shape).copy()
        velocity_x = np.broadcast_to(
            np.asarray(velocity_x_m_s, dtype=float), shape
        ).copy()
        velocity_y = np.broadcast_to(
            np.asarray(velocity_y_m_s, dtype=float), shape
        ).copy()
        if not (
            np.all(np.isfinite(depth))
            and np.all(np.isfinite(velocity_x))
            and np.all(np.isfinite(velocity_y))
        ):
            raise ValueError("Initial state must contain only finite values.")
        if np.any(depth < self.config.minimum_depth_m):
            raise ValueError(
                "This v0.1 solver is wet-only: every cell must exceed minimum_depth_m."
            )
        conserved = np.stack(
            [depth, depth * velocity_x, depth * velocity_y], axis=-1
        )
        return ShallowWater2DState(conserved=conserved)

    def right_going_gaussian_state(
        self,
        *,
        still_water_depth_m: float,
        amplitude_m: float,
        center_x_m: float,
        sigma_x_m: float,
    ) -> ShallowWater2DState:
        for name, value in {
            "still_water_depth_m": still_water_depth_m,
            "amplitude_m": amplitude_m,
            "sigma_x_m": sigma_x_m,
        }.items():
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive.")
        x = self.grid.x_centers_m
        increment = amplitude_m * np.exp(
            -0.5 * ((x - center_x_m) / sigma_x_m) ** 2
        )
        depth_1d = still_water_depth_m + increment
        linear_celerity = math.sqrt(
            self.config.gravity_m_s2 * still_water_depth_m
        )
        discharge_1d = increment * linear_celerity
        velocity_1d = discharge_1d / depth_1d
        return self.state_from_primitive(
            depth_m=np.broadcast_to(depth_1d, (self.grid.ny, self.grid.nx)),
            velocity_x_m_s=np.broadcast_to(
                velocity_1d, (self.grid.ny, self.grid.nx)
            ),
        )

    def primitive(self, state: ShallowWater2DState) -> tuple[np.ndarray, ...]:
        self._validate_state(state)
        depth = state.conserved[..., 0]
        velocity_x = state.conserved[..., 1] / depth
        velocity_y = state.conserved[..., 2] / depth
        return depth, velocity_x, velocity_y

    def _validate_state(self, state: ShallowWater2DState) -> None:
        expected = (self.grid.ny, self.grid.nx, 3)
        if state.conserved.shape != expected:
            raise ValueError(
                f"State shape must be {expected}, got {state.conserved.shape}."
            )
        if not np.all(np.isfinite(state.conserved)):
            raise FloatingPointError("State contains non-finite values.")
        if np.any(state.conserved[..., 0] < self.config.minimum_depth_m):
            raise FloatingPointError(
                "Wet-only solver encountered a depth below minimum_depth_m."
            )

    def _left_boundary_conserved(
        self, primitive: BoundaryPrimitive
    ) -> np.ndarray:
        if len(primitive) != 3:
            raise ValueError(
                "left_boundary_primitive must be a (depth, velocity_x, velocity_y) tuple."
            )
        depth, velocity_x, velocity_y = (float(value) for value in primitive)
        if not all(math.isfinite(value) for value in (depth, velocity_x, velocity_y)):
            raise ValueError("Left-boundary primitive values must be finite.")
        if depth < self.config.minimum_depth_m:
            raise ValueError(
                "Left-boundary depth must be at least minimum_depth_m."
            )
        row = np.array(
            [depth, depth * velocity_x, depth * velocity_y], dtype=float
        )
        return np.broadcast_to(row, (self.grid.ny, 3)).copy()

    def stable_time_step_s(
        self,
        state: ShallowWater2DState,
        *,
        left_boundary_primitive: BoundaryPrimitive | None = None,
    ) -> float:
        depth, velocity_x, velocity_y = self.primitive(state)
        celerity = np.sqrt(self.config.gravity_m_s2 * depth)
        rate = (
            (np.abs(velocity_x) + celerity) / self.grid.dx_m
            + (np.abs(velocity_y) + celerity) / self.grid.dy_m
        )
        maximum_rate = float(np.max(rate))
        if left_boundary_primitive is not None:
            boundary = self._left_boundary_conserved(left_boundary_primitive)
            boundary_depth = boundary[:, 0]
            boundary_u = boundary[:, 1] / boundary_depth
            boundary_v = boundary[:, 2] / boundary_depth
            boundary_celerity = np.sqrt(
                self.config.gravity_m_s2 * boundary_depth
            )
            boundary_rate = (
                (np.abs(boundary_u) + boundary_celerity) / self.grid.dx_m
                + (np.abs(boundary_v) + boundary_celerity) / self.grid.dy_m
            )
            maximum_rate = max(maximum_rate, float(np.max(boundary_rate)))
        if maximum_rate <= 0 or not math.isfinite(maximum_rate):
            raise FloatingPointError("Invalid characteristic propagation rate.")
        return self.config.cfl_target / maximum_rate

    def _physical_flux(self, conserved: np.ndarray, axis: int) -> np.ndarray:
        depth = conserved[..., 0]
        velocity_x = conserved[..., 1] / depth
        velocity_y = conserved[..., 2] / depth
        pressure = 0.5 * self.config.gravity_m_s2 * depth**2
        if axis == 0:
            return np.stack(
                [
                    conserved[..., 1],
                    conserved[..., 1] * velocity_x + pressure,
                    conserved[..., 1] * velocity_y,
                ],
                axis=-1,
            )
        if axis == 1:
            return np.stack(
                [
                    conserved[..., 2],
                    conserved[..., 2] * velocity_x,
                    conserved[..., 2] * velocity_y + pressure,
                ],
                axis=-1,
            )
        raise ValueError("axis must be 0 (x) or 1 (y).")

    def _rusanov_flux(
        self, left: np.ndarray, right: np.ndarray, *, axis: int
    ) -> np.ndarray:
        left_flux = self._physical_flux(left, axis)
        right_flux = self._physical_flux(right, axis)
        left_depth = left[..., 0]
        right_depth = right[..., 0]
        normal_index = 1 if axis == 0 else 2
        left_normal_velocity = left[..., normal_index] / left_depth
        right_normal_velocity = right[..., normal_index] / right_depth
        left_speed = np.abs(left_normal_velocity) + np.sqrt(
            self.config.gravity_m_s2 * left_depth
        )
        right_speed = np.abs(right_normal_velocity) + np.sqrt(
            self.config.gravity_m_s2 * right_depth
        )
        maximum_speed = np.maximum(left_speed, right_speed)
        return 0.5 * (left_flux + right_flux) - 0.5 * maximum_speed[..., None] * (
            right - left
        )

    def _ghost_cells(
        self,
        conserved: np.ndarray,
        *,
        left_boundary_primitive: BoundaryPrimitive | None = None,
    ) -> np.ndarray:
        padded = np.empty(
            (self.grid.ny + 2, self.grid.nx + 2, 3), dtype=float
        )
        padded[1:-1, 1:-1] = conserved

        if self.config.boundary_x == "periodic":
            padded[1:-1, 0] = conserved[:, -1]
            padded[1:-1, -1] = conserved[:, 0]
        else:
            padded[1:-1, 0] = conserved[:, 0]
            padded[1:-1, -1] = conserved[:, -1]
            if self.config.boundary_x == "reflective":
                padded[1:-1, 0, 1] *= -1.0
                padded[1:-1, -1, 1] *= -1.0

        if left_boundary_primitive is not None:
            if self.config.boundary_x == "periodic":
                raise ValueError(
                    "A prescribed left boundary is incompatible with periodic boundary_x."
                )
            padded[1:-1, 0] = self._left_boundary_conserved(
                left_boundary_primitive
            )

        if self.config.boundary_y == "periodic":
            padded[0, :] = padded[-2, :]
            padded[-1, :] = padded[1, :]
        else:
            padded[0, :] = padded[1, :]
            padded[-1, :] = padded[-2, :]
            if self.config.boundary_y == "reflective":
                padded[0, :, 2] *= -1.0
                padded[-1, :, 2] *= -1.0
        return padded

    @staticmethod
    def _minmod(first: np.ndarray, second: np.ndarray) -> np.ndarray:
        same_sign = first * second > 0.0
        limited = np.where(
            np.abs(first) <= np.abs(second), first, second
        )
        return np.where(same_sign, limited, 0.0)

    def _fluxes(
        self,
        conserved: np.ndarray,
        *,
        left_boundary_primitive: BoundaryPrimitive | None,
    ) -> tuple[np.ndarray, np.ndarray]:
        padded = self._ghost_cells(
            conserved,
            left_boundary_primitive=left_boundary_primitive,
        )
        if self.config.spatial_order == 1:
            flux_x = self._rusanov_flux(
                padded[1:-1, :-1], padded[1:-1, 1:], axis=0
            )
            flux_y = self._rusanov_flux(
                padded[:-1, 1:-1], padded[1:, 1:-1], axis=1
            )
            return flux_x, flux_y

        slope_x = np.zeros_like(padded)
        slope_x[:, 1:-1] = self._minmod(
            padded[:, 1:-1] - padded[:, :-2],
            padded[:, 2:] - padded[:, 1:-1],
        )
        slope_y = np.zeros_like(padded)
        slope_y[1:-1] = self._minmod(
            padded[1:-1] - padded[:-2],
            padded[2:] - padded[1:-1],
        )
        if self.config.boundary_x == "periodic":
            slope_x[:, 0] = slope_x[:, -2]
            slope_x[:, -1] = slope_x[:, 1]
        elif self.config.boundary_x == "reflective":
            slope_x[:, 1] = 0.0
            slope_x[:, -2] = 0.0
        if self.config.boundary_y == "periodic":
            slope_y[0, :] = slope_y[-2, :]
            slope_y[-1, :] = slope_y[1, :]
        elif self.config.boundary_y == "reflective":
            slope_y[1, :] = 0.0
            slope_y[-2, :] = 0.0
        left_x = padded[1:-1, :-1] + 0.5 * slope_x[1:-1, :-1]
        right_x = padded[1:-1, 1:] - 0.5 * slope_x[1:-1, 1:]
        lower_y = padded[:-1, 1:-1] + 0.5 * slope_y[:-1, 1:-1]
        upper_y = padded[1:, 1:-1] - 0.5 * slope_y[1:, 1:-1]
        flux_x = self._rusanov_flux(left_x, right_x, axis=0)
        flux_y = self._rusanov_flux(lower_y, upper_y, axis=1)
        return flux_x, flux_y

    def _spatial_operator(
        self,
        conserved: np.ndarray,
        *,
        left_boundary_primitive: BoundaryPrimitive | None,
    ) -> np.ndarray:
        flux_x, flux_y = self._fluxes(
            conserved,
            left_boundary_primitive=left_boundary_primitive,
        )
        return (
            -1.0
            / self.grid.dx_m
            * (flux_x[:, 1:] - flux_x[:, :-1])
            - 1.0
            / self.grid.dy_m
            * (flux_y[1:] - flux_y[:-1])
        )

    def _validate_updated_conserved(self, conserved: np.ndarray) -> None:
        if not np.all(np.isfinite(conserved)):
            raise FloatingPointError("Updated state contains non-finite values.")
        if np.any(conserved[..., 0] < self.config.minimum_depth_m):
            raise FloatingPointError(
                "Wet-only solver encountered a depth below minimum_depth_m."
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
            state, left_boundary_primitive=left_boundary_primitive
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

        start_operator = self._spatial_operator(
            state.conserved,
            left_boundary_primitive=left_boundary_primitive,
        )
        first_stage = state.conserved + selected_step * start_operator
        self._validate_updated_conserved(first_stage)
        if self.config.spatial_order == 1:
            updated = first_stage
        else:
            end_operator = self._spatial_operator(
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
        self._validate_state(next_state)
        diagnostic = self.diagnostics(next_state)
        diagnostic.update(
            {
                "time_step_s": selected_step,
                "stable_time_step_s_before_step": stable_step,
                "cfl_fraction": selected_step / stable_step * self.config.cfl_target,
            }
        )
        return next_state, diagnostic

    def diagnostics(self, state: ShallowWater2DState) -> dict[str, float]:
        depth, velocity_x, velocity_y = self.primitive(state)
        area = self.grid.cell_area_m2
        mass = float(np.sum(depth) * area)
        kinetic = 0.5 * depth * (velocity_x**2 + velocity_y**2)
        potential = 0.5 * self.config.gravity_m_s2 * depth**2
        energy = float(np.sum(kinetic + potential) * area)
        return {
            "time_s": float(state.time_s),
            "step": int(state.step),
            "water_volume_m3": mass,
            "mechanical_energy_integral_per_density_m5_s2": energy,
            "minimum_depth_m": float(np.min(depth)),
            "maximum_depth_m": float(np.max(depth)),
            "maximum_speed_m_s": float(
                np.max(np.sqrt(velocity_x**2 + velocity_y**2))
            ),
        }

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
            left_boundary = (
                left_boundary_function(current.time_s)
                if left_boundary_function is not None
                else None
            )
            stable_step = self.stable_time_step_s(
                current, left_boundary_primitive=left_boundary
            )
            selected_step = min(stable_step, end_time_s - current.time_s)
            left_boundary_end = None
            if left_boundary_function is not None:
                for _ in range(8):
                    left_boundary_end = left_boundary_function(
                        current.time_s + selected_step
                    )
                    endpoint_stable = self.stable_time_step_s(
                        current,
                        left_boundary_primitive=left_boundary_end,
                    )
                    revised_step = min(
                        stable_step,
                        endpoint_stable,
                        end_time_s - current.time_s,
                    )
                    if revised_step >= selected_step * (1.0 - 1.0e-12):
                        selected_step = min(selected_step, revised_step)
                        break
                    selected_step = revised_step
                left_boundary_end = left_boundary_function(
                    current.time_s + selected_step
                )
            current, diagnostic = self.step(
                current,
                time_step_s=selected_step,
                left_boundary_primitive=left_boundary,
                left_boundary_primitive_end=left_boundary_end,
            )
            history.append(diagnostic)
        return current, history

    def state_sha256(self, state: ShallowWater2DState) -> str:
        self._validate_state(state)
        digest = hashlib.sha256()
        digest.update(np.ascontiguousarray(state.conserved).tobytes())
        digest.update(repr(float(state.time_s)).encode("ascii"))
        digest.update(str(int(state.step)).encode("ascii"))
        return digest.hexdigest()

    def probe(self, state: ShallowWater2DState, *, x_m: float, y_m: float) -> dict[str, Any]:
        x_index = int(np.argmin(np.abs(self.grid.x_centers_m - x_m)))
        y_index = int(np.argmin(np.abs(self.grid.y_centers_m - y_m)))
        depth, velocity_x, velocity_y = self.primitive(state)
        return {
            "requested_x_m": float(x_m),
            "requested_y_m": float(y_m),
            "cell_x_m": float(self.grid.x_centers_m[x_index]),
            "cell_y_m": float(self.grid.y_centers_m[y_index]),
            "depth_m": float(depth[y_index, x_index]),
            "velocity_x_m_s": float(velocity_x[y_index, x_index]),
            "velocity_y_m_s": float(velocity_y[y_index, x_index]),
        }
