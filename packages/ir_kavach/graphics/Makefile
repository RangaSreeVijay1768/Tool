# Makefile for building svg symbol files by merging svg files
# representing parts

main_base := $(wildcard g_sig_*_base.svg)
short := $(main_base:_base.svg=_short.svg)
medium := $(main_base:_base.svg=_medium.svg)
long := $(main_base:_base.svg=_long.svg)
#shunt_bases := $(wildcard g_sig_shunt_*_base.svg)
#shunt := $(shunt_base:_base.svg=.svg)

ifeq ($(OS),Windows_NT)
    RM = cmd /C del
else
    RM = rm
endif

.PHONY: all
all: $(short) $(medium) $(long)

clean:
	rm $(short) $(medium) $(long)

# Build short/medium/long svgs by deleting parts
g_sig_%_short.svg: g_sig_%_base.svg
	python svg_delete.py $^ temp.svg medium_pole long_pole
	python svg_merge.py -o $@ g_auto_generated.svg temp.svg
	$(RM) temp.svg
g_sig_%_medium.svg: g_sig_%_base.svg
	python svg_delete.py $^ temp.svg short_pole long_pole
	python svg_merge.py -o $@ g_auto_generated.svg temp.svg
	$(RM) temp.svg
g_sig_%_long.svg: g_sig_%_base.svg
	python svg_delete.py $^ temp.svg short_pole medium_pole
	python svg_merge.py -o $@ g_auto_generated.svg temp.svg
	$(RM) temp.svg


