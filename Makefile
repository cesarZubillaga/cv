# El CV se genera desde content/cv.json: una fuente, una página por idioma.
CHROME ?= google-chrome
PAGES  := index.html es/index.html

.PHONY: all build pdf serve clean

all: build

build:
	python3 build.py

# Los PDF son la impresión de la página, que es lo que lee un ATS.
pdf: build
	$(CHROME) --headless --disable-gpu --no-pdf-header-footer \
		--print-to-pdf=cv.pdf "file://$(CURDIR)/index.html"
	$(CHROME) --headless --disable-gpu --no-pdf-header-footer \
		--print-to-pdf=es/cv.pdf "file://$(CURDIR)/es/index.html"

serve: build
	python3 -m http.server 8000

clean:
	rm -f $(PAGES) cv.pdf es/cv.pdf
