# Body-parameter evidence boundary

Checked 2026-09-10 while the numerical lifecycle comparisons ran. No new
anthropometric coefficients have been imported into the simulator.

The current 120 kg rigid person and its inertia tensor are explicit provisional
inputs. Splitting it into segments will require a consistent definition of
segment endpoints, local axes, centre of mass and inertia reference point.
These cannot be inferred from total body mass alone.

## Primary-source leads

- [de Leva (1996), Adjustments to Zatsiorsky-Seluyanov's segment inertia
  parameters](https://pubmed.ncbi.nlm.nih.gov/8872282/): the verified abstract
  describes translating centre-of-mass and radius-of-gyration definitions from
  the original landmarks to joint centres or other common landmarks. Its source
  population is explicitly limited. This supports careful coordinate mapping;
  it does not supply verified numerical tables through the abstract.
- [NASA, Comparing Theoretically Scaled Biomechanical Models](https://ntrs.nasa.gov/citations/20210022854): the indexed NTRS summary describes scaling
  using anthropometric measurements and calculating segment mass, centre of
  mass, inertia and joint locations. The landing page returned HTTP 403 during
  this check; numerical methods/tables are not yet imported or verified here.
- [NASA, Modeling the Impact of Space Suit Components and Anthropometry on the
  Center of Mass of a Seated Crewmember](https://ntrs.nasa.gov/citations/20100008465):
  the indexed summary treats equipment mass/location and posture separately.
  Its landing page also returned HTTP 403. It is a lead, not validation of this
  wearable apparatus.

## Computer-completable follow-up

Use a source-bound segment schema with explicit local frames, mass, joint
locations and principal inertia. Check total mass, positive physically
consistent inertia, parallel-axis transforms and pose-dependent centre of mass.
Retain adjustable segment dimensions and uncertainty rather than calling one
population-average table a measured model of an arbitrary 120 kg person.
Actual personal dimensions can be entered later; missing measurements do not
block implementing and verifying that schema or the articulated equations.
