# Can dividing the lower volume into more pieces recover enough space?

**A single arrangement shared by all three drawings falls short of every 32 m and 50 m catalogue estimate.** Even after ignoring harnesses, equipment and body interiors, that arrangement reaches only 6.839 L with the specified centre of mass. The smallest 32 m estimate is 7.036 L. At 10 m the conclusion depends on how we treat cells that might be inside the body.

[Exact certificates](../project/nine-lower-capacity.json) | [734-pose comparison](nine-lower-map.md) | [Inventory assumptions](nine-stock-scope.md) | [Calculation](../scripts/nine_lower_capacity.py)

## What changes when the volume can be irregular?

The earlier [rectangular comparison](nine-lower-map.md) restricted two equal shapes to opposite positions. Here each unblocked cell can hold any fraction between zero and one, independently of every other cell. The contents have constant density and each fraction contributes its weight at the cell centre. We allow disconnected pieces and omit walls, supports and access paths. Every selection must balance exactly about the rounded target in all three directions.

| Drawing | Conservative guard | Surface checks | Open body surfaces only |
| --- | ---: | ---: | ---: |
| Short | 3.893 L | 11.230 L | 12.172 L |
| Middle | 2.060 L | 9.202 L | 11.532 L |
| Tall | 0 L | 7.870 L | 11.214 L |
| Same cells on all three | 0 L | 5.036 L | 6.839 L |

The last row requires a single occupancy pattern. The other rows let the pattern change with the drawing. The surface check excludes the sampled body surfaces, including end caps, harness and equipment. It can miss enclosed space. The guard also excludes cells that might be inside a body part, using coordinate bounds that can reject genuinely free space. The last column excludes only crossings of the original open body surfaces. Its very optimistic result still applies only to this field and grid.

The tall drawing explains the conservative zero. Its 3,474 remaining cell centres are all at least 87.66 mm behind the target. The shared field retains 3,200 of these centres, totalling 7.849 L before requiring balance. No positive combination of weights on one side of a plane can balance on that plane. This is a property of the guard. It does not establish that every cell nearer the target is physically occupied.

## How sensitive is this to inventory?

The table uses the [earlier sampled volume estimates](../project/nine-stock-scope.json). The last three columns count how many of the three catalogue estimates are at or below each shared ceiling. Using the alternative bounded values in the same report leaves every count unchanged.

| Inventory | Ideal volume | Catalogue range | Guard | Surface | Open only |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 m | 0.472 L | 1.297–1.896 L | 0/3 | 3/3 | 3/3 |
| 32 m | 2.563 L | 7.036–10.291 L | 0/3 | 0/3 | 0/3 |
| 50 m | 4.274 L | 11.731–17.160 L | 0/3 | 0/3 | 0/3 |

All three ideal volumes fall below the shared surface ceiling. With separate placements the short, middle and tall surface ceilings admit three, two and one of the 32 m catalogue estimates respectively. The tall drawing remains below every 50 m catalogue estimate even in the open-only comparison. These are volume comparisons. The catalogue ratios are estimates, the 32 m case omits additional reserve, and no required length is established here.

**Next check.** For the 10 m comparison, resolve possible enclosure around the target on the tall drawing before refining the shape. If the obstruction persists, redistributing cells within this field cannot fix the balance. Changing the mass centre would require a separate motion comparison.

## How the ceilings were checked

The target is the [map origin](../project/nine-lower-map.json), rounded to 0.001 mm. Coordinates in the certificate are integer offsets in half-cell units. For cell index x along a dimension of length n, the coordinate is 2x + 1 − n. The x index changes fastest.

Let each free centre be **v** and its selected fraction be w. Because the sum of w**v** must be zero, total selected cells equals the sum of w(1 − **a**·**v**) for any vector **a**. Each term is at most max(0, 1 − **a**·**v**). The sum of these maxima is an upper bound that can be checked without optimization.

The solver proposes fractions and a vector. The file encodes full cells in `fullHex`, fractional cells as index, numerator and denominator in `partial`, and the vector as rational pairs in `dual`. Integer arithmetic verifies all three moments vanish, the selected cells are available, and their total equals the upper bound. This proves optimality in the stated model. Converting to litres uses the map's numerical step size. The [independent tests](../scripts/test_nine_lower_capacity.py) also cover tiny fields with known exact answers.

## Reproduce

Use a fresh output path. SciPy is needed to solve the linear programs. Different optimum selections can have the same exact total.

```shell
python -B -m scripts.nine_lower_capacity --output tmp/lower-capacity-repeat.json
python -B -m unittest scripts.test_nine_lower_capacity
```
