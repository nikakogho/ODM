# R07/R08/R14 actual-current winding join

This checkpoint connects the existing fixed-fixture launch/capture/retrieval
model to an inductive motor, finite battery/DC bus and compliant gear mesh.
It is not the final moving-body or distributed-cable integration seal.

## What is now different

The controller requests a force, but no longer injects that force directly.
Its request becomes a bounded current demand and a bounded inverter duty.
Actual current produces motor torque; motor/gear relative displacement produces
mesh torque; that actual torque accelerates the clutch input and wound drum.
All continuous derivatives use the **same RK4 stage states**. Clutch/brake
subflows preserve their existing finite-inertia switching behavior.

The motor owns 0.0002 kg m² and the separate gear output owns 0.0088 kg m²
in the provisional reference. The reduced benchmark's reflected 0.06 kg m²
is not added again. The parameter constructor rejects that duplication.
The current loop uses explicit provisional 60 A demand saturation and 0.5 ohm
proportional gain. Demand saturation is not an instantaneous clamp on actual
inductive current and is not a verified controller hardware limit.

## Accounting and switch semantics

The mechanical model's drive work is now an internal power transfer. Whole
system accounting includes battery chemical energy, bus and motor electrical
energy, both physical drive rotors, mesh deformation, reel/projectile/spring
energies, all dissipations and the existing signed material-energy export.
It does **not** subtract the internal drive work a second time. The driver
also records fixed-housing angular impulse. These fixed-housing reactions
are not yet applied to a moving chassis/harness.

The modeled isolation fault explicitly opens the battery contactor and places
the motor in a resistive phase-snubber circuit. Current and rotor speed remain
continuous and then decay dynamically. This requires that physical topology;
it is **not** a claim that losing a hand command, losing inverter control power,
or opening the bought ESC's battery lead produces this response. Unpowered
inverter diode paths and the final command/power-loss taxonomy remain open.

BMS disconnection latches; dump switching and current-loop requests are sampled
at the step boundary. Coarse/fine comparisons must therefore check switching
outcomes, not only an energy balance. Domain guards reject unresolved electrical
time constants and invalid bus/OCV states. A joined snapshot includes every
electrical coordinate, heat integral and BMS latch plus the complete mechanical
state and model, with integrity checking. It cannot be restored as a standalone
mechanical snapshot while silently discarding driver state.

## Checks and fixed gates

- Identity driver reproduces every legacy mechanical field exactly.
- Fixed-duty, open-clutch integration agrees with an independent six-coordinate
  matrix exponential, not another invocation of the joined solver.
- Stored physical-rotor energy agrees with the independent analytical sum.
- Isolation retains nonzero current and dissipates the stored inductive energy.
- JSON restart reproduces later states exactly; altered model/state is rejected.
- BMS latch and voltage/timestep/invalid-input guards are exercised.
- Continuous 15 s launch-to-hold tests use the existing 100 ± 2 N and 0.01 m/s
  hold gates and 0.01 J numerical residual gates. Weak-brake and early-isolation
  cases must fail the hold requirement, rather than being hidden as successes.
- Refinement retains 2 mm final position/paid length, 2 N peak tension and
  1 ms capture-time gates with matching capture/hold/fault outcomes.

The free rope is still a massless elastic span with an explicitly open signed
material-energy port. Closing that port with spatial moving rope mass and
moving-body reactions is the next mechanics obligation; this join does not
make that missing work disappear.

## Retained campaign results

At 20 microseconds, both 10 Nm brake cases retain 99.65057 N after the 12 s
isolation fault. The weak 2 Nm brake and early-isolation cases retain 0 N:
their failure is the required counterexample outcome. Peak actual current
over every physics step is 7.15565 A in the late-fault cases; this is only
the 100 N fixture duty, not a bound on the final machine's current.

The 100/20 microsecond comparison passes all unchanged gates. The successful
cases differ by 0.000824 N in final tension and 0.000000619 m in final paid
length. The early-isolation counterexample differs by 0.001727 m in paid
length, closer to the 2 mm gate; it must not be described as negligible.
Capture-time difference is 80 microseconds and peak-tension difference is
0.000238 N. Maximum fine-run whole-system energy residual is 2.40e-6 J.

Evidence is retained under `simulation/results/r14-electrical-coarse-v1`,
`r14-electrical-fine-v1`, and `r14-electrical-comparison-v1`. The comparison
records hashes of every input result. The plot uses saved 10 ms samples;
reported maxima use all physics steps. Its geometry and labels were inspected.

![Actual current and brake fault response](../simulation/results/r14-electrical-comparison-v1/actual-current-transfer.png)

The initial tension spike is launch loading. The drum then overspools to
about 6.8 m while the receiver is only 3 m away, so the line remains slack
during much of the subsequent retrieval. That excess payout and the signed
rope-energy export are reasons to test distributed moving rope next, not
reasons to declare the simple model physically complete.

The source-frozen full regression `r14-electrical-full-v1` passed **1,407
tests**, with zero failures, errors or skips and no source changes during
the run (1,432.7 s wall time including discovery/reporting). This includes
the ten new common-stage/driver tests and all previous repository tests.
Unpromoted experiments under `work/` are deliberately not represented as
part of that regression or as enabled runtime physics.

### Reusable port extraction

After the sealed checkpoint, the same driver RHS was exposed as
`electrical_port` for the closed-material join. The 15 s isolation/clutch-open
case was run side by side against the actual `1ad7644` implementation:
151 sampled complete-state comparisons (including the final state) agree
exactly across 150,000 steps. Eleven focused port/transfer tests pass,
including malformed reusable-port state rejection. Evidence is
`work/r14-port-extraction-v1.json` and its executable verification script.
This focused extraction check is not presented as a new full regression.
