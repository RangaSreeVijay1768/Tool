PACKAGE := ir_kavach

# Directory to copy the resulting PDF the self-contained HTML documents
OUTPUT_DIR := .

# Phony subgoals, each corresponds to a subfolder containing Makefile,
# which can produce PDF and HTML versions of a document.
# Some of html have relative references to images and cannot be freely copied.
DOCUMENTS := $(patsubst %/,%,$(wildcard *-*-*/))

.PHONY: all
all: $(PACKAGE)_merge.bib $(DOCUMENTS)
	@echo
	@echo "Documents generated:" 
	@-for doc in $(DOCUMENTS); do echo "  $$doc"; done

.PHONY: $(DOCUMENTS)
$(DOCUMENTS):
	@echo ---- Generating document $@ ----
	make -C $@
	mkdir -p $(OUTPUT_DIR)/
	cp $@/$@.pdf $(OUTPUT_DIR)/

$(PACKAGE)_merge.bib: $(PACKAGE).bib $(wildcard */*.bibentry)
	cat $^ > $(PACKAGE)_merge_temp.bib
	rsync --checksum $(PACKAGE)_merge_temp.bib $(PACKAGE)_merge.bib
	rm $(PACKAGE)_merge_temp.bib

.PHONY: clean
clean:
	-for doc in $(DOCUMENTS); do make -C $$doc clean; done
