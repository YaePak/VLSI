#!/bin/bash
# EDAC Spectre batch – runs inside the Cadence VM. Output -> ~/edac/out, packed to /dev/sdb
source ~/.bashrc >/dev/null 2>&1
W=${JOBDIR:-~/edac/job}; O=${OUTDIR:-~/edac/out}; mkdir -p $O; cd $W
M=/home/buet/cadence/gpdk090_v4.6/models/spectre/gpdk090.scs
grep -n "^ *section\|^ *endsection\|statistics" $M ${M%/*}/*.scs 2>/dev/null | head -60 > $O/model_sections.txt
SECS=$(grep -h "^ *section" $M | awk '{print $2}' | tr '\n' ' ')
echo "sections: $SECS" >> $O/model_sections.txt
sed -n 1,35p $M > $O/model_top.txt
MD=${M%/*}
grep -n "section\|^ *model\|subckt\|statistics\|vary\|process\|mismatch\|correlate" $MD/gpdk090_mos.scs | head -150 > $O/mos_info.txt
NM=$(grep -oE "^ *(model|subckt|inline subckt) +[A-Za-z0-9_]*nmos1v[A-Za-z0-9_.]*" $MD/gpdk090_mos.scs | head -1 | awk '{print $NF}')
PM=$(grep -oE "^ *(model|subckt|inline subckt) +[A-Za-z0-9_]*pmos1v[A-Za-z0-9_.]*" $MD/gpdk090_mos.scs | head -1 | awk '{print $NF}')
NM=${NM%.*}; PM=${PM%.*}
[ -z "$NM" ] && NM=gpdk090_nmos1v; [ -z "$PM" ] && PM=gpdk090_pmos1v
echo "NM=$NM PM=$PM" >> $O/model_sections.txt
TT=$(echo $SECS | tr ' ' '\n' | grep -i -m1 -E '^(NN|TT|tt|nn)$'); [ -z "$TT" ] && TT=$(echo $SECS | awk '{print $1}')
echo "TT=$TT" >> $O/model_sections.txt
run1 () { # file sec temp vdd tag
  sed -e "s/__SEC__/$2/g" -e "s/__TEMP__/$3/g" -e "s/__VDD__/$4/g" -e "s/) nmos1v /) $NM /" -e "s/) pmos1v /) $PM /" $1 > /tmp/r_$5.scs
  ( cd /tmp && timeout 1500 spectre -format psfascii -raw $O/$5.raw /tmp/r_$5.scs > $O/$5.log 2>&1 )
  echo "$5 rc=$? $(grep -c -i 'error' $O/$5.log) errs" >> $O/status.txt
}
for f in ${LIST:-cell_*.scs chain_*.scs chainB_*.scs sys_vectors.scs sys_cp.scs sys_rand.scs cfg_*.scs blk_*.scs mc_cp.scs}; do
  run1 $f $TT 27 1.2 ${f%.scs}_TT
done
if [ -n "$PVT" ]; then
  for c in $PVT; do  # c = SEC:TEMP:VDD
    s=${c%%:*}; r=${c#*:}; t=${r%%:*}; v=${r#*:}
    run1 sys_cp.scs $s $t $v sys_cp_${s}_${t}_${v}
  done
fi
cp $W/*.json $O/ 2>/dev/null
cd $(dirname $O) && tar czf /tmp/out.tgz $(basename $O) && sudo dd if=/tmp/out.tgz of=/dev/sdb bs=1M oflag=direct conv=fsync; sync
echo "== DONE $(ls $O | wc -l) files, $(du -sh /tmp/out.tgz)"; tail -40 $O/status.txt
