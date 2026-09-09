# E04 brake topology and mass sanity check

The brake must remain connected to the loaded capstan when the motor clutch or
torque limiter opens. It need not sit directly on the slow output shaft.
Candidate topology: motor → disconnect/limiter → brake shaft → gearbox → capstan.
This keeps the brake on the **load side of the disconnect**, at gearbox input
speed. Gearbox/shaft breakage still defeats this holding path; this is not an
independent fall-arrest system or physical-use authorization.

The modeled equivalent output holding torque remains 9.8 × 16 × 0.92 =
144.256 Nm. E03's round 150 Nm screen was a separate provisional candidate.
The single equivalent brake port combines brake and backdriven transmission
dissipation; its heat cannot be read as a separately verified brake temperature.

Published comparison, checked 9 September 2026:
[Kendrion Classic Line catalogue, service brake table on PDF page 4](https://www.kendrion.com/fileadmin/user_upload/Downloads/Brochures_and_Flyers/Industrial_Brakes/brochure-spring-applied-brake-classic-line-2019.11.pdf).
Size 11 service brake lists 7–14 Nm, 30 ms coupling time, 1.75 kg·cm² rotating
inertia and 2.9 kg assembly mass. These are **service-brake**, not merely static
holding-brake figures. The catalogue is a plausibility reference, not a selected
or quoted component. Its conditions, air-gap dependence, wear and actual torque
curve require the corresponding instructions and eventual supplier confirmation.

Its rotating inertia alone reflects to 0.000175 × 16² = 0.0448 kg·m² at the
capstan. Therefore the exploratory 0.002 kg·m² disconnected output state was
not a credible value for this topology. Use **0.06 kg·m² provisionally** for the
brake plus retained transmission/output components, preserving total connected
inertia 0.33 kg·m². The difference stays with the motor side. Both partitions
still need measured inertias and an actual assembly model.

Use a **30 ms smooth torque rise** after mechanical disconnection; screen 100 ms
as an adverse response. The smooth profile is an assumption, not a digitized
vendor torque curve. A local interlock applies it without first waiting for a
central controller to stop a disconnected motor. This interlock remains a
design requirement, not an off-the-shelf feature proven by the catalogue.

Two example brakes weigh 5.8 kg before mounts. They may fit within the explicit
40 kg equipment allowance but do not prove the complete device fits it. Price,
gearbox/brake adapters, coil supply, monitoring and packaging remain open.
The motors stay the owned Flipsky 63100 140 KV; no purchases are proposed here.
