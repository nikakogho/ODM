"""SI rigid-body mass properties and necessary-only bounding-box screens.

No geometry fitting, state mutation, CAD collision test or strength claim.
Tensors are about each body's COM in its declared local axes. Rotations map
component-local vectors into assembly axes; centers use assembly coordinates.
"""
from dataclasses import dataclass
from numbers import Real
import numpy as np


def array(value, shape):
    raw = np.asarray(value, dtype=object)
    if raw.shape != shape or any(not isinstance(x, Real) or isinstance(x, (bool, np.bool_)) for x in raw.flat):
        raise ValueError('Explicit real numeric array with the required shape')
    try:
        result = np.asarray(raw, dtype=float)
    except (OverflowError, TypeError) as error:
        raise ValueError('Representable finite SI values required') from error
    if not np.all(np.isfinite(result)):
        raise ValueError('Finite SI values required')
    return result


def positive_mass(value):
    if not isinstance(value, Real) or isinstance(value, (bool, np.bool_)):
        raise ValueError('Positive finite mass in kg required')
    try:
        result = float(value)
    except (OverflowError, TypeError) as error:
        raise ValueError('Representable finite mass required') from error
    if not np.isfinite(result) or result <= 0:
        raise ValueError('Positive finite mass in kg required')
    return result


def inertia_tensor(value):
    tensor = array(value, (3, 3))
    tolerance = 1e-12 * max(float(np.max(abs(tensor))), 1e-30)
    if np.max(abs(tensor-tensor.T)) > tolerance:
        raise ValueError('Symmetric COM inertia tensor required')
    tensor = .5*tensor+.5*tensor.T
    scale = max(float(np.max(abs(tensor))), 1e-30)
    normalized = tensor/scale
    second = .5 * np.trace(normalized) * np.eye(3)-normalized
    if min(np.linalg.eigvalsh(normalized)) < -tolerance/scale or min(np.linalg.eigvalsh(second)) < -tolerance/scale:
        raise ValueError('Physical COM inertia and principal-moment triangle inequalities required')
    return tensor


def rotation_matrix(value):
    rotation = array(value, (3, 3))
    if not np.allclose(rotation.T@rotation, np.eye(3), atol=1e-12, rtol=0) or abs(np.linalg.det(rotation)-1) > 1e-12:
        raise ValueError('Proper orthonormal local-to-assembly rotation required')
    return rotation


def parallel_axis(mass, displacement):
    mass = positive_mass(mass)
    d = array(displacement, (3,))
    result = mass * ((d@d)*np.eye(3)-np.outer(d, d))
    if not np.all(np.isfinite(result)):
        raise ValueError('Mass-property arithmetic overflow')
    return result


def box_inertia(mass, dimensions):
    mass = positive_mass(mass)
    dimensions = array(dimensions, (3,))
    if min(dimensions) <= 0:
        raise ValueError('Positive full box dimensions in meters required')
    squared = dimensions**2
    return inertia_tensor(np.diag(mass/12*(squared.sum()-squared)))


def annulus_y_inertia(mass,dimensions,bore_diameter):
    """Uniform annular cylinder, symmetry axis local Y; full SI dimensions."""
    mass=positive_mass(mass);dim=array(dimensions,(3,));bore=positive_mass(bore_diameter)
    if min(dim)<=0 or abs(dim[0]-dim[2])>1e-12 or bore>=dim[0]:raise ValueError('Positive annulus with matching outer diameters and open bore')
    radii=(dim[0]**2+bore**2)/4
    transverse=mass*(3*radii+dim[1]**2)/12;axial=.5*mass*radii
    return inertia_tensor(np.diag([transverse,axial,transverse]))


@dataclass(frozen=True)
class Component:
    mass_kg: float
    center_m: tuple
    inertia_kg_m2: tuple
    rotation: tuple = ((1., 0., 0.), (0., 1., 0.), (0., 0., 1.))

    def __post_init__(self):
        object.__setattr__(self, 'mass_kg', positive_mass(self.mass_kg))
        object.__setattr__(self, 'center_m', tuple(array(self.center_m, (3,))))
        for field, validator in (('inertia_kg_m2', inertia_tensor), ('rotation', rotation_matrix)):
            object.__setattr__(self, field, tuple(map(tuple, validator(getattr(self, field)))))


def combine(components):
    """Return one component in assembly axes, centered on the aggregate COM."""
    components = tuple(components)
    if not components or any(not isinstance(x, Component) for x in components):
        raise ValueError('Nonempty explicit component inventory required')
    mass = positive_mass(sum(x.mass_kg for x in components))
    # Relative coordinates reduce loss of significance for translated assemblies.
    reference = np.array(components[0].center_m)
    offset = sum((x.mass_kg*(np.array(x.center_m)-reference) for x in components), np.zeros(3))/mass
    center = reference+offset
    tensor = np.zeros((3, 3))
    for x in components:
        rotation = np.array(x.rotation)
        tensor += rotation@np.array(x.inertia_kg_m2)@rotation.T
        tensor += parallel_axis(x.mass_kg, (np.array(x.center_m)-reference)-offset)
    return Component(mass, tuple(center), tuple(map(tuple, tensor)))


def box_screen(component, dimensions, envelope_center=(0., 0., 0.)):
    """Necessary moment bounds only; passing does not prove package fit."""
    if not isinstance(component, Component):
        raise ValueError('Explicit component required')
    dimensions = array(dimensions, (3,))
    if min(dimensions) <= 0:
        raise ValueError('Positive full envelope dimensions required')
    offset = np.array(component.center_m)-array(envelope_center, (3,))
    rotation = np.array(component.rotation)
    about_envelope = rotation@np.array(component.inertia_kg_m2)@rotation.T + parallel_axis(component.mass_kg, offset)
    second = .5*np.trace(about_envelope)*np.eye(3)-about_envelope
    half = dimensions/2
    second_bounds = component.mass_kg*half**2
    inertia_bounds = second_bounds.sum()-second_bounds
    if not np.all(np.isfinite(np.r_[about_envelope.ravel(), second_bounds])):
        raise ValueError('Mass-property arithmetic overflow')
    tolerance = 1e-12*max(float(np.max(inertia_bounds)), 1e-30)
    center_inside = bool(np.all(abs(offset) <= half))
    inertia_ok = np.diag(about_envelope) <= inertia_bounds+tolerance
    second_ok = np.diag(second) <= second_bounds+tolerance
    return dict(necessary_bounds_pass=bool(center_inside and np.all(inertia_ok) and np.all(second_ok)),
                center_inside=center_inside, inertia_about_envelope_kg_m2=about_envelope.tolist(),
                inertia_bounds_kg_m2=inertia_bounds.tolist(), second_moment_bounds_kg_m2=second_bounds.tolist(),
                inertia_axis_pass=inertia_ok.tolist(), second_moment_axis_pass=second_ok.tolist(),
                scope='Necessary moment and COM bounds only; not sufficient geometry fit, manufacturability or strength.')
