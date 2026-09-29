# N09 public rope inputs: what the present stiffness does not establish

Checked 29 September 2026. No rope has been selected or ordered, and no
manufacturer has approved this application.

## Direct primary-source observations

Samson's 2024 [Line Selection Guide](https://www.samsonrope.com/docs/default-source/brochures/rm_line_selection_guide_web.pdf),
PDF page 3, gives an approximate average elastic stiffness of **810 kN** for
5 mm AmSteel-Blue and approximate average breaking strength of **5,400 lb**.
The column labels and row were checked in a rendered page, not inferred from
flattened table text. The retrieved nine-page PDF is retained in
`work/n09-rope-source-v1/samson-line-selection-2024.pdf`.

The manufacturer's [product table](https://www.samsonrope.com/defense/amsteel--blue)
lists 1.5 kg per 100 m for 5 mm, which matches the current 0.015 kg/m density.
Its elongation percentages vary with load fraction; they do not define a
single, measured constant EA for this assembly. Public product-family data
does not identify our damping, bending rigidity, creep, conditioning or batch.

[Marlow's sheave guidance](https://www.marlowropes.com/us/services/faqs/)
gives 8:1 as a general diameter ratio for most ropes including Dyneema and
explicitly notes dependence on load, speed, construction, coating and duty.
The [profile guidance](https://www.marlowropes.com/us/performance/maximising-performance/)
calls for a supporting round groove, typically about 10% larger than the rope,
and cautions against V grooves. This is cross-product screening guidance,
not a rating or fatigue-life prediction for a Samson rope in our guide.

## Consequence for the simulation

The current direct-route case uses EA = 250 kN. Its numerical qualification
must remain labelled at that assumed value. It cannot qualify the public
810 kN rope class simply because the diameter and density happen to match.
The catalogue quantity has force units and maps to axial rigidity EA, not
Young's modulus in Pa and not a spring stiffness in N/m. A uniform span's
axial spring stiffness is EA/L.

After the source-frozen geometry/refinement campaign, retain its results and
run a separately named public-input candidate at EA = 810 kN, with fresh
equilibrium and unchanged accuracy gates. Use 500 kN and 1 MN as explicitly
assumed sensitivity points around that candidate, not catalogue tolerance
limits. Damping remains independently assumed; do not tune it to suppress a
failure. The older 2.5 MN regime remains a separate high-stiffness stress case.

The current 60 mm nominal sheave/5 mm rope ratio is 12, and the 86 mm barrel
surface/5 mm ratio is 17.2. Those geometric ratios do not resolve the actual
groove fit, out-of-plane escape, deposited winding, splice, termination, wear
or cyclic-bending questions. No breaking-strength value is converted into a
human-support working-load approval.

There is no new empirical calibration claim. This review makes a concrete
additional input regime mandatory before the detailed route is called
representative of a commercially identifiable rope.
