# Copyright (c) Prover Technology AB, 2015, all rights reserved.

# Example Makefile for building a PDF/HTML document with
# prover-asciidoc templates

SHELL := bash
DOC := IR-KA-UM
TEMPLATES ?= $(INTERNALTOOLS)/asciidoc-templates
THEME := Charter

include $(TEMPLATES)/asciidoc.mk

.PHONY: all clean

$(DOC).xml: *.adoc

all: $(DOC).pdf $(DOC).html

clean:
	rm -f $(DOC).{html,tex,pdf,xml,bibx} docinfo.html
	rm -rf _latexmk


