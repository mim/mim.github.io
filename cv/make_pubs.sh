#!/bin/bash -eux
# Adapted from bib2html.sh in mim.github.io: convert CV bibunit aux files
# to sectioned publications HTML. Run after compiling cv.tex + bibtex bu1..bu4.
AUXDIR=../build
FILES=(chapter journal conference workshop)
NAMES=("Theses, Chapters" "Journal" "Conference" "Other")
ALLHTML=pubs.html; ALLBIBHTML=pubs_bib.html; ALLABSHTML=pubs_abs.html
for file in $ALLHTML $ALLABSHTML; do
cat > $file <<EOF
---
layout: default
title: Publications -- Michael I Mandel
---
<div class="page-header">
<h1>Publications</h1>
</div>
EOF
done
cat > $ALLBIBHTML <<EOF
---
layout: default
title: BibTeX for Publications -- Michael I Mandel
---
<div class="page-header">
<h1>Publications</h1>
</div>
EOF
for n in 1 2 3 4; do
  NAME=${NAMES[$n-1]}; FILE=${FILES[$n-1]}
  BIB="mandel_${FILE}.bib"; HTML="mandel_${FILE}.html"
  BIBHTML="mandel_${FILE}_bib.html"; ABSHTML="mandel_${FILE}_abstracts.html"
  ( cd $AUXDIR ; aux2bib bu${n}.aux | grep -v '@comment' ) > $BIB
  bibtex2html --both -nf poster Poster -nf slides Slides -nf http Demo -nf code Code $BIB
  for file in $HTML $ABSHTML; do
    sed -i "0,/<table>/d" $file
    sed -i "\|</table>|,+22d" $file
    sed -i "s/$BIBHTML/$ALLBIBHTML/" $file
    sed -i "s/$ABSHTML/$ALLABSHTML/" $file
  done
  echo -e "<h2>$NAME</h2>\n<table>\n" >> $ALLHTML; cat $HTML >> $ALLHTML; echo -e "</table>\n" >> $ALLHTML
  echo -e "<h2>$NAME</h2>\n<table>\n" >> $ALLABSHTML; cat $ABSHTML >> $ALLABSHTML; echo -e "</table>\n" >> $ALLABSHTML
  sed -i "0,/<body>/d" $BIBHTML
  sed -i "\|<hr><p><em>|,+22d" $BIBHTML
  sed -i "s/$BIB/$NAME/" $BIBHTML
  cat $BIBHTML >> $ALLBIBHTML
  rm $BIB $HTML $BIBHTML $ABSHTML
done
