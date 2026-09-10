# Do not mistake the current fixture for the final cable/design

The recent continuous material runs use **EA = 6,000 N**, 3 m receiver range,
and a **100 N target load**. These are explicitly declared developmental
fixture inputs. They do not establish the former provisional 5 mm HMPE input
EA = 2.5 MN, a 16 m useful line, or support of a 120 kg person plus equipment.

At equal element spacing, the wave-speed/CFL ratio between those stiffnesses
is sqrt(2,500,000 / 6,000), about **20.4**. Simply replacing the number in the
present explicit integration method would substantially increase cost. It is
not acceptable to retain a soft numerical cable and relabel it realistic, or
to invoke missing hardware measurements as the reason this software gap
remains open.

The next R12/R13 integration work must therefore include:

1. Explicit stiffness/mesh/runtime sweeps, distinguishing axial-wave force
   peaks from slow supported motion.
2. A verified stiff/implicit or justified reduced axial treatment, tested
   against resolved explicit cases, without treating numerical loss as heat.
3. Closed mass, momentum and energy with rotational carrier/body motion.
4. Full-load and full-travel cases with the actual chosen cable's declared
   constitutive range, not the 100 N fixture alone.

Cable material is unbought and may change, but a softer real cable would need
its own elongation, load, dynamic response and feasibility screen. Solver
convenience is not a sufficient design justification.

Similarly, the 10 Nm fixture brake is not automatically the full-system brake.
The load torque changes with both target tension and wound radius. Dynamic
energy, hold torque, response time and thermal duty must be screened separately.
The current winding-drum candidate is an alternative to the older traction
capstan/flaked-store candidate, not evidence that the two architectures have
silently become one physical assembly.
