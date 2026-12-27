#!/bin/sh
# uso: PARTS="poses0 pe0 ..." TRAF="pisca0 transito1 ..." roda.sh   (testrua nos 2 nucleos, testtraf so' no Nestopia; poucos processos de cada vez)
cd "$(dirname "$0")/../.." || exit 1; D=build/test; mkdir -p $D; rm -f $D/*.log
make 2>&1 | grep -iE "error|warn|Trace" && exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; N=tools/testes/nucleos
{ for p in $PARTS; do for c in ${CORES:-mesen nestopia}; do echo "$p $c testrua"; done; done; for p in $TRAF; do echo "$p nestopia testtraf"; done; } |
xargs -P ${JOBS:-$(( $(nproc) / 2 ))} -L 1 sh -c 'PART=$0 timeout 100 python3 tools/$2.py '$N'/$1_libretro.so nes-city-drive.nes '$D'/$0.$1.png > '$D'/$0.$1.log 2>&1; echo "rc $?" >> '$D'/$0.$1.log'
for f in $D/*.log; do echo "$(basename $f .log): $(grep -v '^pose\|^tela\|^carro dir' $f | tr '\n' ' ' | tail -c 620)"; done
