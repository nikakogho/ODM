# R13 receiver and passive support boundary contract

Inspection of `integration_i2_supported_transition_3d._contact_wrenches` shows
that the historical wall center of pressure is selected from an attitude
control target and clipped to a pad envelope. Ground forces also include
explicit locomotion/position control. These are controlled support assumptions,
not passive fixed-pad constitutive laws. The old path must remain unchanged for
legacy-off equivalence; the new path must not silently inherit its balancing.

Next implementation scope:

- An already-captured receiver spring acts on the owned cable endpoint mass,
  against a declared fixed world target. Its elastic energy and damping heat
  are tracked. Its capacity is a validity/failure guard, not proof of retention
  on arbitrary wall material. Capture and actual release remain R14/R15.
- Passive wall pads attach to specified lower-body local points. Each force
  acts at the current rotated point and produces the actual moment about the
  lower COM. No center-of-pressure selection or attitude-canceling torque.
- The plane normal points into free space; positive penetration is the
  negative signed plane distance. Spring energy is one-sided quadratic.
  A penetration-weighted closing damper gives continuous force at first
  contact and nonnegative heat: `N = k*d + c*d*max(d_dot,0)` when `d>0`.
  Here `c` has units N s/m^2, not the old linear damper's N s/m.
- All boundary forces enter the common articulated/material force balance
  before traction normal pressure and Coulomb modes are solved. Boundary
  potential is included once, and damping gets a separate named heat ledger.

Required checks include analytical spring/pad power identities, rotated lever
arms, free separation, capacity rejection, exact disabled-path equivalence,
common force/energy residuals, restart binding, time refinement and contact
crossing refinement. Short toy tests do not qualify a realistic supported
120 kg configuration or settle the practical stiff-solver requirement.

Pads initially omit tangential friction. That omission is explicit; normal
support cannot be credited with vertical traction. Additional foot/wall contact
and load sharing must be specified where the scenario requires them.

## First integration evidence: one campaign gate remains failed

The boundary ports and their separate heat ledger are implemented. Focused
verification passed 27 tests; full regression passed 1,036 tests with exact IDs
and unchanged inputs. The six-run onset/release campaign completed with exact
restarts and state refinement below 1e-13, but its 1e-8 J energy gate failed at
the finest (0.5 microsecond) step: maximum errors were 1.013e-8 and 1.024e-8 J.
The coarser 1/2 microsecond results were below 1.6e-9 J. These failed results
are retained in `simulation/results/r13e-support-boundary/campaign`.

The similar error in both contact directions and worsening at finer steps
suggest accumulated floating-point error in the large battery charge state,
but this is a hypothesis until a component-level diagnostic confirms it.
The gate has not been loosened, and this campaign is not marked passed.

Follow-up: [battery update diagnosis and correction](r13-battery-roundoff.md)
identified the dominant discrepancy and added optional compensated summation.
The separate corrected campaign passes all eight unchanged gates, with maximum
energy error 6.98e-10 J. This closes this short boundary-port campaign, not R13.
