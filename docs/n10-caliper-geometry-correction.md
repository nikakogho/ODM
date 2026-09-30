# Caliper package correction, before moving-bank integration

The cached manufacturer PFS47 drawing (2009 revision, SHA256
`aab979f2cbe19bd3506f880f8900d7efe208914e53855ca17ed0a679e1b230ba`)
was visually rechecked on 30 September. The front view dimensions are
5.060 in across and 5.352 in overall height: **128.524 x 135.9408 mm**.
The old 90 x 90 x 80 mm uniform-box caliper proxies cannot represent that
occupied envelope. Their radial placement also failed to establish pad
contact at the model's 79.502 mm braking radius. The catalogue dimension is
disc radius minus 0.870 in, not the former caliper-box center radius.

This invalidates any inference from the old package's clear proxy boxes to
actual caliper fit. It does not invalidate the explicitly supported bench's
separate torque/air calculations, but those calculations do not qualify the
old package or inertia tensor. A real changed package needs fresh equilibrium
and affected trajectories; saved old motion must not simply be relabelled.

`work/n10-caliper-geometry-screen-v1` screens 24 conditional orientations/
axial offsets using the correct front envelope. The axial bounding dimension
is **110 mm assumed**, not a newly verified catalogue dimension. The old mass
2.49 kg per caliper is retained, with a changed box inertia and COM; no mass is
deleted. The front envelope's asymmetric mounting-ear extension is included
when relating its box center to the braking datum.

The first surviving candidate locates housings 25 mm behind their disc in the
shaft direction and uses diametrically opposed radial datums. Its only
caliper AABB overlaps are with each caliper's own disc. These overlaps are
named for review, not blanket permission to penetrate any material. There
are no non-disc caliper bounding-box flags in that candidate. The existing
overall package envelope remains about 0.700 x 1.235 x 0.836 m: not compact.

The screen is a useful way to remove the undersized proxy, not finished CAD.
Required next: locate actual disc slot/pads, piston and spring envelope, float
travel, mounting shoulder bolts/brackets, fastener access, hoses, port/vent
directions and tolerances. The 110 mm axial assumption must be replaced or
bounded against the drawing before clearance can be credited. Component-level
piston ownership must use the resulting frame, not an arbitrary global axis.

The saved `candidate.json` is not the runtime default. It is a fresh candidate
for N03/N04/N11 integration; neither current held-swivel trajectories nor the
supported bank mission silently changes its geometry.

The focused candidate test passes (one test, 0.104 s): all four radial datums,
rotation matrices, mass preservation and actual N04 model reconstruction.
An unnecessary extra cold legacy run was stopped before completion and is
retained as aborted, not included in a passing test count.

Reproduce: `python -m work.n10_caliper_geometry_screen
work/n09-swivel-next-mesh-v3/100.json --output FRESH_PATH`.
