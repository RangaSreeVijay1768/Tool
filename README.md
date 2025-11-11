# ir_kavach

Repository for the Indian Railways project with BHEPL.

= GA special features

Some features in the Prover iLock GA for IR Kavach are special.

== Signals with varying height

The symbols used by IR are special in that main signals have different
length depending on whether the signal has a co-located calling on,
and/or shunt signal. To avoid having to duplicate the symbol drawing
for these very similar symbols we are using a "`base`" svg file that
contains graphics for all variations of the symbol, e.g. contains
three different lengths of the signal pole. The svg files that are
actually used are created by deleting these extra variations. This
applies to any svg file whose name ends with `_base`. From each of
these three different symbols are generated, with suffixes `_short`,
`_medium` and `_long`. See the `Makefile` in the `graphics` folder of
the package for details.

