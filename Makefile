
.PHONY: all
all: graphics doc

.PHONY: graphics
graphics:
	make -C packages/ir_kavach/graphics

.PHONY: doc
doc:
	make -C doc
