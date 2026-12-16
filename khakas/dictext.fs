REQUIRE ./../cleave.fs
REQUIRE ./phonetics.fs

%0001 CONSTANT dictflag-no-envoice
%0010 CONSTANT dictflag-poss
%0100 CONSTANT dictflag-rus
%1000 CONSTANT dictflag-composite

%10000 CONSTANT dictflag-pred
%100000 CONSTANT dictflag-no-pl
%1000000 CONSTANT dictflag-poss-stem
%10000000 CONSTANT dictflag-before-c
%100000000 CONSTANT dictflag-ass-perf

:noname  ( dictflags -- )
  ." <"
  cleave[ dictflag-no-envoice AND IF ." +no-envoice" THEN
       ][ dictflag-poss AND IF ." +poss" THEN
       ][ dictflag-rus AND IF ." +rus" THEN
       ][ dictflag-composite AND IF ." +composite" THEN
       ][ dictflag-pred AND IF ." +pred" THEN
       ][ dictflag-ass-perf AND IF ." +ass-perf" THEN
       ][ dictflag-no-pl AND IF ." +no-pl" THEN ];  ( )
  ." >"
  ; IS .dictflags

: stem-postprocess-auto-no-envoice  { D: stem dict -- }
  stem last-sound [CHAR] т = IF
    stem prev-sound vowel? IF
      dict dict-headword COUNT  stem  STRING-PREFIX? IF
        dictflag-no-envoice dict dict-flags !
  THEN THEN THEN
  ;
: stem-postprocess  { D: stem dict -- }
  \ stem dict stem-postprocess-auto-no-envoice
  ;


GET-CURRENT dictionary-wordlist SET-CURRENT

: +poss  ( -- )
  dictflag-poss dictionary-ptr @ dict-flags +! ;

: +rus  ( -- )
  dictflag-rus dictionary-ptr @ dict-flags +! ;

: +unvoiced ( -- )
  dictflag-no-envoice dictionary-ptr @ dict-flags +! ;

: +composite ( -- )
  dictflag-composite dictionary-ptr @ dict-flags +! ;

: +pred  dictflag-pred dictionary-ptr @ dict-flags +! ;
: +no-pl  dictflag-no-pl dictionary-ptr @ dict-flags +! ;
: +ass-perf  dictflag-ass-perf dictionary-ptr @ dict-flags +! ;
: poss-stem  ( "word" -- )  dictflag-poss-stem add-stem ;
: before-c  ( "word" -- )  dictflag-before-c add-stem ;

SET-CURRENT
