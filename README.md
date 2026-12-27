<img src="assets/dt_link_toolkit_icon.png" align="right" width="110" alt="Drawing of the Borromean rings">

# DT Link Toolkit

DT Link Toolkit is a collection of Python programs for working with diagrams of knots and links, which are entered as signed Dowker–Thistlethwaite (DT) codes. The programs draw a diagram in 2D, build a 3D curve of the link, search for its diagrams with the fewest crossings (minimal diagrams) and compare them, find the symmetry of a diagram, change crossings and show the links that result, and convert between the common notations for knots and links. All programs run from the command line, and most of them also have a window.

## Programs

The launcher `DT_Link_Toolkit.py` starts each program by its name in the first column of the table. Programs marked with an asterisk have no window.

| Program | What it does | File |
| --- | --- | --- |
| `draw` | draws a diagram and builds a 3D curve of the link | `draw_dt_original_labelsV5_10.py` |
| `score` | searches for and compares minimal diagrams | `score_diagramV2_6.py` |
| `puncture` | draws a diagram with each region outside in turn | `enumerate_puncturing_dt.py` |
| `canonical` | gives the canonical DT code of a diagram | `canonical_dt_V2_1.py` |
| `crossings` | counts the symmetry-distinct crossings | `spheremaps.py` |
| `strand-passage` | changes crossings and shows the resulting links | `strand_passage_guiV4_3.py` |
| `convert` | converts notations and computes polynomials | `dt_converter.py` |
| `find`\* | looks up links in the tables of SnapPy | `find_link_in_snappy.py` |
| `figure` | reads a DT code from a picture | `figure_to_dt_V3_1.py` |
| `grid`\* | searches for the smallest grid diagram | `grid_diagram.py` |
| `bing`\* | constructs Bing doubles | `bing_double.py` |

Two further scripts are started without the launcher. `check_two_dt.py` compares the links of two DT codes, and `audit_xyz.py` checks a 3D curve against a DT code. The remaining Python files are modules that the programs share. An ending such as `V5_10` in a file name gives the version of the program, and the launcher starts the newest version in the folder.

## System requirements

- Python 3.10 to 3.13.
- The Python packages listed in `requirements.txt`.
- [SnapPy](https://snappy.computop.org) 3.2 with Spherogram 2.3, which simplify, identify and compare the links.
- Tk, which the programs use for their windows. It comes with the Python installers from python.org and Anaconda. Homebrew provides it separately, for example as `python-tk@3.13`, and Debian and Ubuntu as `python3-tk`.
- Optionally [SageMath](https://www.sagemath.org), which adds the Jones polynomials to `strand-passage` and the linking matrices and some polynomials to `check_two_dt.py`. The other programs do not need it.

The toolkit was tested on macOS 15 (Apple M1 Max) with Python 3.13.9, NumPy 2.3.5, NetworkX 3.5, Matplotlib 3.10.6, SciPy 1.16.3, pandas 2.3.3, openpyxl 3.1.5, scikit-image 0.25.2, Pillow 12.0.0, SnapPy 3.2 and Spherogram 2.3, and with SageMath 10.6. It needs no special hardware. It has not been tested on Linux or Windows, and the commands below are written for macOS and Linux.

## Installation

```bash
git clone https://github.com/DiLiuLab/DT_Link_Toolkit.git
cd DT_Link_Toolkit
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m pip install snappy==3.2 spherogram==2.3
```

The installation takes a few minutes. If `python3 --version` shows a version older than 3.10 or newer than 3.13, the third line has to name a supported version, for example `python3.13 -m venv .venv`. This line creates a separate Python environment. The fourth line activates it and has to be repeated in the folder of the toolkit whenever a new terminal window is opened. SnapPy and Spherogram are installed in fixed versions because newer versions have not been tested with the toolkit.

If SageMath is installed, the launcher uses it on the command line, and SageMath then needs the following packages as well.

```bash
sage -pip install snappy==3.2 spherogram==2.3 pandas openpyxl
```

The option `--interp python`, written before the name of a program, runs the program without SageMath. If a package is installed later, `python3 DT_Link_Toolkit.py --rescan --list` makes the launcher find it.

Two commands check the installation. The first lists the programs and the Python interpreters that the launcher has found. After a complete installation, the Python of the new environment is followed by `[tkagg, snappy, skimage]`. The second converts a set of knots and links into every notation and back. It takes less than a minute and ends with the line `all checks passed`.

```bash
python3 DT_Link_Toolkit.py --list
python3 DT_Link_Toolkit.py convert --selftest
```

## Quick start

The launcher opens a window from which the programs can be started. With the name of a program, it opens the window of that program, and with further options it runs the program on the command line. The exception is `strand-passage`, which opens its window unless `--nongui` is given. The option `--help` lists the options of a program, and in most windows a question mark beside a field explains it.

```bash
python3 DT_Link_Toolkit.py
python3 DT_Link_Toolkit.py draw
python3 DT_Link_Toolkit.py draw --help
```

In the text below, `convert` stands for the whole command `python3 DT_Link_Toolkit.py convert`, and the names of the other programs are used in the same way.

The next command draws the Borromean rings and builds a 3D model of them.

```bash
python3 DT_Link_Toolkit.py draw --dt "DT: [(-12,-10),(-4,-2),(-8,-6)]" \
    --output borromean.svg --xyz borromean.xyz --shells-glb --glb-rod-diameter 3
```

It takes a few seconds and writes the drawing (`borromean.svg`), the coordinates of the 3D curve (`borromean.xyz`) and a 3D model (`borromean_shells.glb`). The program also checks the curve. The line `[ok] xyz topology audit: curve link isometric to DT link (vol 7.3277)` means that the curve is the link of the DT code.

The programs write their files into the current folder and replace files of the same name. Except for `draw`, they do not create new folders, so a folder that is given in a file name must already exist. Programs that are started from the window of the launcher use the folder of the toolkit.

## DT codes

To write the DT code of a diagram, follow the first component (ring) from any point and number its passages through the crossings consecutively from 1, then continue the numbering along the other components. Every crossing must receive one odd and one even number. If a crossing between two components receives two odd or two even numbers, one of these components has to be started one crossing later. The code lists the even numbers that are paired with the odd numbers 1, 3, 5, …, in this order and with one pair of parentheses for each component. A minus sign means that the strand passes over the other one at the even number, and an even number without a sign means that it passes under. This is the convention of SnapPy. The trefoil, for example, is `DT: [(4, 6, 2)]`.

- A component with a single number needs a comma after the number. The Hopf link is written `DT: [(4,), (2,)]`. Without the commas, some of the programs read the code as that of a knot.
- On the command line, a code must begin with `DT:` and be enclosed in quotation marks.
- `convert -i "CODE" --to dt` (`--to dt-flips` for a code with a flip vector, see below) writes a code in the form that all programs accept, or says what is wrong with it. This helps with codes that are copied from a paper, because they often contain a longer minus sign (−), a line break or braces, which some of the programs do not accept.
- `convert` also gives the code of a tabulated link from its name (`convert -i "6^2_3" --to dt`), and `figure` reads a code from a picture. The command `plink`, which is installed with SnapPy, opens an editor for drawing a link by hand, and its Info menu shows the DT code.

### Mirror images and flip vectors

A DT code does not distinguish a diagram from its mirror image. In a composite link (connected sum), which joins several knots or links, each part can even be reflected separately, so that one code can describe several different links. The granny knot and the square knot, for example, share the code `DT: [(10, 6, 2, 4, 12, 8)]`. Where this matters, a flip vector fixes the diagram. It is a list with the digit 0 or 1 for each crossing and is written after the code, inside the same quotation marks.

```text
DT: [(10, 6, 2, 4, 12, 8)], [0,0,1,1,0,1]     granny knot
DT: [(10, 6, 2, 4, 12, 8)], [0,1,0,0,0,1]     square knot
```

The digits follow the order of the numbers in the code. Seen in the direction of the strand that passes the crossing at the smaller of its two numbers (regardless of the minus sign), the other strand crosses from right to left if the digit is 0 and from left to right if it is 1. Changing every digit gives the mirror image. All programs read codes with and without a flip vector, and `convert --to dt-flips` writes a code with its flip vector.

Without a flip vector, every program chooses one of the possible diagrams, and the choices can differ. The trefoil above, for example, is drawn left-handed by `draw` but read as right-handed by `convert`, and for many links even the 2D drawing and the 3D curve from one run of `draw` are mirror images of each other. Results for codes without a flip vector therefore hold only up to mirror image. A flip vector should always be given if the handedness matters and for every composite link.

## Using the programs

### 2D drawings (`draw`)

The following command draws a link with four components and 14 crossings.

```bash
python3 DT_Link_Toolkit.py draw --no-xyz --output link.svg \
    --dt "DT: [(-8,-12,16),(-24,-22,-28,-26),(-10,-14,-2),(-20,-6,-18,-4)]"
```

The option `--no-xyz` leaves out the 3D curve, which is described in the next section. The drawing shows the number of each passage on the piece of strand that leads to the crossing, a name (c1, c2, …) at each crossing and arrows along the strands. `--hide-labels`, `--hide-crossing-ids` and `--no-arrows` omit them. The file extension (`.svg`, `.pdf` or `.png`) sets the format.

The option `--layout` sets how the diagram is arranged. If a diagram is drawn on a sphere, its strands divide the sphere into regions, which are called faces. In the plane, one of these faces lies outside. The first four layouts of the table place a face with the most sides outside, and the program lists all faces with this number of sides. Another face is chosen by the crossings around it, for example with `--puncture-face c3,c6,c8,c14`.

| Layout | Use |
| --- | --- |
| `tutte` (default) | most diagrams |
| `shaped-tutte` | long diagrams such as chains, with the outer face on an ellipse or a rounded rectangle |
| `cylinder-tutte` | closed chains and other ring-shaped diagrams, with a second face as the hole in the middle |
| `spread-tutte` | diagrams with many kinks (small loops of one strand) and bigons (faces with only two sides), which the other layouts crowd together |
| `sphere-stereo`, `holed-tutte`, `planar`, `spring`, `kamada` | other arrangements, which often add crossings that the diagram does not have |

After each drawing, the program tests whether the curves meet only at the crossings of the diagram, and it prints `[ok] audit: no false crossings` if they do. Otherwise it prints a warning, which also appears in red at the top of the drawing. The drawing should then not be used, and another layout, usually `spread-tutte`, gives a correct one.

### 3D curves (`draw`)

The program also places the diagram on a sphere of radius 50 and builds a closed curve for each component. At every crossing, the upper strand passes outside the sphere and the lower strand inside, each by up to 5 units. The radius and this distance are set with `--sphere-radius` and `--crossing-offset`, and a negative offset, written `--crossing-offset=-5`, gives the mirror image.

The `.xyz` file lists the coordinates of the points on the curves, one point per line, with an empty line between components. This is not the XYZ format for molecules, and programs such as PyMOL cannot read it. `--shells-glb` writes a `.glb` file for 3D software such as ChimeraX. It contains the sphere and the two spheres between which the strands run, and with `--glb-rod-diameter 3` also the strands as solid tubes, all as separate objects. The option `--sphere-layout` sets the shape on which the curve is built.

| `--sphere-layout` | Shape |
| --- | --- |
| `spherical-kamada` (default) | sphere, with the crossings placed by the method of Kamada and Kawai |
| `stereo-safe` | sphere, with the crossings arranged as in the 2D drawing (most reliable for many crossings) |
| `raw-kk` | free form, in which each crossing keeps its own distance from the center |
| `shaped-kamada` | ellipsoid, cylinder, capped cylinder or torus (`--surface-shape`) |
| `cubic-kamada` | cube, with smooth or right-angled strands (`--cube-style`) |
| `grid-diagram` | grid diagram, with all vertical segments in one plane and all horizontal ones in another |
| `sheet` | flat, bent or twisted sheet, for long links |
| `chain` | straight chain, for links whose components form an open chain |

At the end, SnapPy compares the space around the 3D curve (its exterior) with that around the link of the DT code. If the code has a flip vector, the Jones polynomials are compared as well, which also tests the handedness.

- `[ok]` means that the curve is the link of the DT code (up to mirror image if the code has no flip vector).
- `[WARN] … undecided` means that SnapPy cannot decide, even if the volumes in this line differ. This is normal for links whose exterior is not hyperbolic, such as the Hopf link, the trefoil, other torus links and the four-component link above. A flip vector helps here, because the Jones polynomials are then compared.
- `[FAIL]` means that the curve has become another link. Its files are written nevertheless and should not be used. If the code has a flip vector, the program stops with an `[error]` line instead and writes no curve, as it does for the square knot above. In both cases, `--sphere-layout stereo-safe` builds a correct curve, together with `--layout spread-tutte` if the 2D drawing has false crossings.

### Minimal diagrams of a link (`score`)

Many links have several minimal diagrams, that is, diagrams with the smallest possible number of crossings. `score` searches for them and compares them.

```bash
python3 DT_Link_Toolkit.py score --dt "DT: [(-6, -10, -2, -12), (-8, -4)]" \
    --checkpoint L6a1.jsonl --xlsx L6a1.xlsx --svg L6a1.svg
```

This example, the link 6²₃ or L6a1, takes about half a minute and gives two diagrams. The four-component link above takes about ten minutes and usually gives four. The codes that are found are recorded in the file given with `--checkpoint` (`chainV2.jsonl` if none is given), and a later search with the same file continues from them. Every link needs a file of its own, and the program stops with an `[error]` line if it finds another link in the file. In its window, the program names a separate file for each DT code by itself. The file `canonical_cache.json`, which also appears in the folder, speeds up later searches and can be deleted.

The search is random. In one round, the program applies 30 random Reidemeister moves (`--backtrack-steps`), which change the diagram but not the link, and simplifies the result. A run (a "call" in the messages of the program) consists of 200 rounds (`--backtrack-rounds`) and records every diagram that has the fewest crossings found so far. After eight runs, the recorded codes are sorted into distinct diagrams, where a diagram and its mirror image count as one. If the last four runs still added a new diagram, further batches of eight runs follow until two batches in a row add none, up to 256 runs (`--max-calls`). With `--rounds 20`, for example, the search consists of exactly 20 runs.

A search can miss a diagram, so a link can have more minimal diagrams than the program finds. As a test, the search was run on the 196 prime alternating knots with up to ten crossings, whose 509 minimal diagrams are known exactly from the flyping theorem, and it found all of them. The option `--check` tells whether a diagram, given by its DT code, is among those found.

For most links with five or more components, the calculation of the symmetry would take too long and is left out, which the program reports in a line that begins with `[complexity]`. The symmetry term of the score (see below) is then 0. `--canonical-limit 0` calculates the symmetry in every case, which can take hours.

The program prints one line for each of the three diagrams with the highest composite scores, in which `strands` gives the number of passages through crossings on each component, `|Aut|` the number of symmetries, and `mult` the number of recorded codes that belong to the diagram. The workbook written with `--xlsx` contains all diagrams, and the figure written with `--svg` shows up to 60 of them (`--max-draw`). The workbook also lists the symmetry-distinct crossings, the number of different drawings in the plane and other quantities, which are explained in its sheet `metric_legend`. The composite score, by which the diagrams are ordered, is the mean of four terms between 0 and 1.

| Term | Definition |
| --- | --- |
| strand balance | mean of the normalized entropy of the lengths of the components and 1/(1 + the coefficient of variation of these lengths), where the length of a component is the number of its passages through crossings |
| diagram symmetry | mean of 1 − 1/*a* and 1 − 1/*g*, where *a* is the number of symmetries of the diagram that carry upper strands onto upper strands, and *g* is the number of symmetries of its 3D layout on the sphere |
| face regularity | mean of 1/(1 + the coefficient of variation of the numbers of sides of the faces) and 1/(1 + the number of bigons) |
| sphere energy | lowest Coulomb energy known for the same number of equal charges on a sphere, divided by that of equal charges at the crossings (`Thomson energy` in the workbook) |

The score serves only to compare the diagrams of one link.

### Symmetry and plane drawings of a diagram (`canonical`, `crossings`, `puncture`)

```bash
python3 DT_Link_Toolkit.py canonical --dt "DT: [(4, 6, 8, 2)]"
python3 DT_Link_Toolkit.py crossings --dt "DT: [(4, 6, 8, 2)]"
python3 DT_Link_Toolkit.py puncture --dt "DT: [(4, 6, 8, 2)]" --svg atlas.svg
```

A diagram has many DT codes, which depend on the starting points, the directions and the order of its components. `canonical` selects one of them by a fixed rule, so all codes of a diagram and of its mirror image give the same result. The time grows steeply with the number of components, to about 20 s for the four-component link above. Both `canonical` and `crossings` give the symmetry group of the diagram on a sphere.

`crossings` also counts the symmetry-distinct crossings. Two crossings are equivalent if a symmetry of the diagram carries one onto the other. In a molecule with this diagram, the number of symmetry-distinct crossings depends on the chain, which can be achiral or chiral, with or without a direction, and the program gives it for all four cases. DNA is chiral and has a direction. The figure-eight knot of the example has one symmetry-distinct crossing if its chain is achiral and two if it is chiral. The program considers the diagram on a sphere and also flat in the plane, and prints the smaller number (N). A model that is built on a sphere can therefore have more symmetry-distinct crossings than this number. The window of `crossings` draws the diagram as symmetrically as possible and marks equivalent crossings with the same color.

`puncture` draws the diagram with each of its faces outside in turn and shows every different drawing once. Drawings that are mirror images of each other count as the same. With `--distinguish-chirality`, a drawing and the one with the upper and lower strands exchanged at every crossing are shown separately.

### Strand passages (`strand-passage`)

A strand passage exchanges the upper and the lower strand at one crossing. In the window of `strand-passage`, a click on a crossing makes the exchange and shows the simplified result in a new window, in which the next crossing can be chosen. On the command line, `--nongui` simplifies the diagram and makes the exchange at every crossing in turn. It then repeats this once for every different result whose code still has more than two components.

```bash
python3 DT_Link_Toolkit.py strand-passage --nongui --out passages.xlsx \
    --dt "DT: [(6,-8),(-10,12),(-2,4)]"
```

This example, the link L6n1, takes about half a minute. It writes a workbook, in which each exchange has one row, and a figure, `passages_overview.svg`, which shows the different results of the first and of the second exchange in separate columns. In the workbook, `flipped_crossing` is the even number of the crossing that was changed, `DT_code_chosen` is the code of the result without the prefix `DT:`, and `svg_card_id` is its number in the sheet `card_index`, which lists the results in the order of the figure. The colors in the figure do not mark the original components. A component that has come free no longer appears in the code, but it is counted in the column `topological_components`.

This program should be run with SageMath, which calculates the Jones polynomials that tell the results apart. Polynomials that differ only by a power of their variable *q*, or by exchanging *q* and 1/*q*, count as equal, because mirror images and the directions of the components are not distinguished. Without SageMath, different links with the same numbers of crossings and components are shown as one. For links with many crossings, `--backtrack-rounds 20` shortens the calculation, but some results may then keep more crossings than necessary.

### Notations, names and polynomials (`convert`, `find`)

```bash
python3 DT_Link_Toolkit.py convert -i "6^2_3"
python3 DT_Link_Toolkit.py convert -i "DT: [(4, 6, 2)]" --to dt-flips,pd,braid,name --polynomials
python3 DT_Link_Toolkit.py find --dt "DT: [(-12,-10),(-4,-2),(-8,-6)]" --output matches.tsv
```

`convert` recognizes the notation of its input and writes the diagram in every other notation or in those given with `--to`. It reads and writes DT codes with and without flip vectors, alphabetical, hexadecimal and unsigned DT codes, Gauss codes, planar diagram (PD) codes, braid words and the names in the tables of Rolfsen and of Hoste and Thistlethwaite. `--list-formats` shows an example of each. The recognized notation is given in the line `[input]` and should be checked, because a braid word written as a plain list can be mistaken for another notation. `--from` sets the notation, for example `--from braid`. In the Gauss code of a link, the components are separated by vertical bars, as in `1,-2 | 2,-1` or `O1U2 | O2U1`.

DT codes without a flip vector and plain Gauss codes do not record which mirror image is meant, and an unsigned DT code always stands for an alternating diagram. A name is read as the mirror image that is stored in the table, and two names of one link can give opposite mirror images, as `3_1` and `K3a1` do. The line `[chirality]` states whether the input determined the mirror image, and the program warns about notations that lose information.

`--polynomials` adds the Alexander, Conway, Jones and HOMFLY-PT polynomials. `convert` writes the Jones polynomial in the variable *t*. With SageMath, `strand-passage`, `score` and `check_two_dt.py` write it in the variable *q* of SnapPy, where *q*² = *t* and the sign is opposite for links with an even number of components.

`find` searches SnapPy's tables for links that match one or more DT codes and writes the results to a tab-separated file. The tables contain only prime links, so composite links such as the granny knot are never found. Links without a hyperbolic exterior, such as torus links, are found only if the tables contain the same DT code. For these, `convert --simplify --to name` can still give the name, because it removes unnecessary crossings first.

### Comparison of links (`check_two_dt.py`, `audit_xyz.py`)

`check_two_dt.py` simplifies the diagrams of two DT codes and compares the numbers of crossings and components, the Jones polynomials and the exteriors of their links. It then repeats the comparison for the mirror image of the first link. The example compares the granny knot with the square knot.

```bash
python3 check_two_dt.py --skip-backtrack \
    --dt1 "DT: [(10, 6, 2, 4, 12, 8)], [0,0,1,1,0,1]" \
    --dt2 "DT: [(10, 6, 2, 4, 12, 8)], [0,1,0,0,0,1]"
```

Two links are different if the line `Jones equal up to mirror + framing (q^n)?` ends in `False`, as it does here. If the line ends in `True` and the exteriors match (are isometric), this is strong evidence that the two links are the same. Different numbers of crossings prove nothing, because a diagram is not always reduced to the smallest number. Without `--skip-backtrack`, the program searches further for smaller diagrams. For codes without flip vectors, the Jones polynomials need SageMath, and the script is then started with `sage -python` instead of `python3`.

`audit_xyz.py` compares a 3D curve with a DT code, as `draw` does at the end.

```bash
python3 audit_xyz.py borromean.xyz "DT: [(-12,-10),(-4,-2),(-8,-6)]"
```

### DT code from a picture (`figure`)

`figure` follows the strands of a diagram in a picture (PNG or JPEG) and prints its DT code with and without the flip vector. Every component needs a color of its own, the background should be plain, and the strand that passes under must have a gap at each crossing. The first command below makes such a picture and the second reads it.

```bash
python3 DT_Link_Toolkit.py draw --dt "DT: [(-12,-10),(-4,-2),(-8,-6)]" --no-xyz \
    --hide-labels --hide-crossing-ids --no-arrows --dpi 100 --output diagram.png
python3 DT_Link_Toolkit.py figure diagram.png --max-gap 80 --validate --annotate check.png \
    --colors "B:31,119,180 O:255,127,14 G:44,160,44"
```

`--colors` takes a letter and the red, green and blue values for each component. Without it, the program finds the colors by itself, but it can mistake lettering or the dark side of a shaded strand for a component. A shaded strand is described by two entries with the same letter. `--max-gap`, in pixels, has to be larger than the longest gap in the picture. Otherwise the program prints a wrong code after lines that begin with `[warn]`. A picture about 1,000 pixels wide is sufficient, and larger ones take much longer.

The program prints the code `DT: [(6, 8), (10, 12), (2, 4)]`, which differs from the one that was drawn because the numbering starts elsewhere. `canonical` gives the same result for both. `--validate` builds the link of the code with Spherogram, but it cannot tell whether the picture was read correctly. The picture written with `--annotate` shows the numbers that the program assigned and should be compared with the original.

### Grid diagrams and Bing doubles (`grid`, `bing`)

```bash
python3 DT_Link_Toolkit.py grid --dt "DT: [(4, 6, 2)]" --figure grid.svg --xyz grid.xyz
python3 DT_Link_Toolkit.py bing --dt "DT: [(-4,), (-2,)]" --component 1
```

A grid diagram consists of vertical and horizontal segments, and the vertical ones always pass over. `grid` searches for the smallest grid diagram of a link, prints it in the notation of the KnotInfo database and states whether it is proved to be the smallest. `--xyz` writes it as a 3D curve. By default, the grid may show another diagram of the same link, and `--same-diagram` keeps the diagram of the code.

`bing` replaces one component of a link by its Bing double and prints the DT code of the result. The Bing double consists of two rings that together follow the component as a double strand and are clasped to each other at two places. In the example, doubling one component of the Hopf link gives the Borromean rings in a diagram with eight crossings. If the component crosses itself, the program adds to the double strand the full twists that the definition of the Bing double requires (framing 0). `--blackboard` leaves them out, which in general gives a different link.

## Checks and reproducibility

With the option `--selftest`, the programs `convert`, `canonical`, `crossings`, `grid` and `bing` compare their results with known ones and end with the line `all checks passed`. Each test takes about a minute or less.

The searches of `score` and the simplifications in `strand-passage`, `check_two_dt.py` and `convert --simplify` use random moves, so repeating a command can give a different result. The option `--seed` of `score` does not change this. The codes that a search has found remain in its `--checkpoint` file and can be evaluated again with `--rounds 0`. All other results are the same each time, except for drawings with the layouts `planar` and `spring`.

## Citation

If you use DT Link Toolkit in published work, please cite it with the date or commit of your copy, and cite SnapPy, on which much of it is built.

> DiLiuLab, DT Link Toolkit (2026), <https://github.com/DiLiuLab/DT_Link_Toolkit>
>
> M. Culler, N. M. Dunfield, M. Goerner and J. R. Weeks, SnapPy, a computer program for studying the geometry and topology of 3-manifolds, <https://snappy.computop.org>

## License and contact

DT Link Toolkit is free software under the [MIT License](LICENSE). Please use the [issues page](https://github.com/DiLiuLab/DT_Link_Toolkit/issues) of the repository for questions and problem reports.
