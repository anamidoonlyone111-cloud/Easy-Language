#!/bin/bash
cd /home/user/.work
curl -s -m 300 -o ara_sentences.tsv.bz2 "https://downloads.tatoeba.org/exports/per_language/ara/ara_sentences.tsv.bz2" &
curl -s -m 300 -o eng-ara_links.tsv.bz2 "https://downloads.tatoeba.org/exports/per_language/eng/eng-ara_links.tsv.bz2" &
curl -s -m 300 -o zh_sentences.tsv.bz2 "https://downloads.tatoeba.org/exports/per_language/cmn/cmn_sentences.tsv.bz2" &
curl -s -m 300 -o eng-zho_links.tsv.bz2 "https://downloads.tatoeba.org/exports/per_language/eng/eng-cmn_links.tsv.bz2" &
wait
curl -s -m 600 -o eng_sentences.tsv.bz2 "https://downloads.tatoeba.org/exports/per_language/eng/eng_sentences.tsv.bz2"
echo FETCH_DONE
ls -la
