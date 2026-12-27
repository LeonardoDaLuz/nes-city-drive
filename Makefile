# ca65/ld65: usa os do sistema; ou aponte a pasta:  make CC65=/caminho/do/cc65/bin/
CC65 ?=
PY = python3
nes-city-drive.nes: build/rua/rua.o src/rua.cfg
	"$(CC65)ld65" -C src/rua.cfg -m build/rua/map.txt -Ln build/rua/labels.txt -o $@ build/rua/rua.o
build/rua/rua.o: src/rua.s build/rua/prg.bin
	"$(CC65)ca65" -g -I build/rua --bin-include-dir build/rua -o $@ src/rua.s
build/rua/prg.bin: tools/genrua.py tools/carro.py tools/objetos.py tools/fundo.py tools/vqlib.py tools/nearest.c tools/linhas.py tools/treinar.py tools/exato.py tools/treino.py tools/treino.c
	mkdir -p build/rua && rm -f build/rua/vq.npz build/rua/obj.pkl build/rua/fundo.pkl && $(PY) tools/genrua.py build/rua
run:
	tools/run.sh nes-city-drive.nes
figuras: build/rua/prg.bin
	$(PY) tools/figuras.py
clean:
	rm -rf build
.PHONY: run figuras clean
