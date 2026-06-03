from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.ingestion.foundational import (
    COMPANY_ALIAS_OVERRIDES,
    build_bicc_reference_records,
    build_boa_brvm24_reference_records,
    build_boa_brvm_bank_reference_records,
    build_cfac_reference_records,
    build_ciec_reference_records,
    build_company_alias_records,
    build_etit_reference_records,
    build_nsia_banque_reference_records,
    build_sdcc_reference_records,
    build_ontc_reference_records,
    build_orac_reference_records,
    build_palc_reference_records,
    build_safc_reference_records,
    build_shec_reference_records,
    build_sgbc_reference_records,
    build_sib_reference_records,
    build_sonatel_reference_records,
    build_sphc_reference_records,
    build_stbc_reference_records,
    build_ttlc_reference_records,
    normalize_alias_value,
)
from app.ingestion.source_profiles import get_company_source_profile


SONATEL_TEXT_SNIPPET = """
POLITIQUE DE DIVIDENDE
EXERCICES
2014
2015
2016
2017
2018
2019
2020
2021
2022
2023
2024

Dividende
(en G XOF)
160
167
167
167
167
136
136
156
167
175
183,9

Dividende net
par action
1 440
1 500
1 500
1 500
1 500
1225
1225
1400
1500
1575
1655

Taux de distribution
(%) Sonatel SA
92%
106%
108%
102%
156%
88%
80%
92%
87%
63%
76%

Compte de resultat consolide
En millions de FCFA
NOTE
2024
2023
2022

Chiffre d affaires
4.2
1 776 443
1 620 701
1 455 049

Resultat d exploitation
619 524
515 709
437 059

Resultat net de l ensemble consolide
393 662
331 748
278 912

Resultat net attribuable aux proprietaires de la maison mere
328 750
279 448
235 974
"""


SIB_TEXT_SNIPPET = """
DONNÉES (EN MILLIARDS DE FCFA)
31/12/2022
31/12/2023
VARIATION %

TOTAL BILAN
1 500
1 606
7 %

CRÉDITS À LA CLIENTÈLE
964
1 037
8 %

DÉPÔTS DE LA CLIENTÈLE
1 271
1 292
2 %

CAPITAUX PROPRES
148
164
11 %

DONNÉES (EN MILLIARDS DE FCFA)
31/12/2022
31/12/2023
VARIATION %

PRODUIT NET BANCAIRE
83,5
95,6
14 %

FRAIS GÉNÉRAUX
-36,0
-38,7
7 %

RÉSULTAT BRUT D’EXPLOITATION
47,6
56,9
20 %

COÛT DU RISQUE
-02,3
-7,99
251 %

RÉSULTAT D’EXPLOITATION
45,3
48,9
8 %

RÉSULTAT AVANT IMPÔTS
46,4
48,7
5 %

RÉSULTAT NET
40,1
43,5
9 %

• Payout (taux de distribution de dividendes) : 63%

◊ De distribuer aux Actionnaires sous forme, de dividendes, la somme de
027 500 000 000

Cette distribution correspond à un dividende de 550 XOF bruts par action
"""


NSIA_BANK_TEXT_SNIPPET = """
1- BILAN (en millions FCFA)
CREANCES SUR LA CLIENTELE 1 307 350  1 536 122
DETTES A L'EGARD DE LA CLIENTELE 1 415 894  1 700 893
CAPITAUX PROPRES ET RESSOURCES ASSIMILEES 189 719  215 330
TOTAL DE L'ACTIF 2 037 064  2 514 388

2 - COMPTE DE RESULTAT (en millions FCFA)
PRODUIT NET BANCAIRE 91 002  97 819
CHARGES GENERALES D'EXPLOITATION - 45 811  - 49 945
RESULTAT BRUT D'EXPLOITATION 37 922  39 400
COUT DU RISQUE - 3 376  537
RESULTAT D'EXPLOITATION 34 546  39 937
RESULTAT AVANT IMPOT 36 312  40 219
RESULTAT NET 34 813  38 112
"""


SGBC_TEXT_SNIPPET = """
CREANCES SUR LA CLIENTELE 2 394 858  2 474 604
DETTES A L'EGARD DE LA CLIENTELE 2 715 307  2 747 507
CAPITAUX PROPRES ET RESSOURCES ASSIMILEES 403 973  451 721
TOTAL 3 437 669  3 614 195

PRODUIT NET BANCAIRE 253 286  263 207
FRAIS GENERAUX -105 585  -99 723
RESULTAT BRUT D'EXPLOITATION 147 701  163 484
COUT DU RISQUE -27 654  -36 235
RESULTAT D'EXPLOITATION 120 046  127 248
RESULTAT AVANT IMPOT 119 617  127 561
RESULTAT NET 97 230  101 228

DIVIDENDE BRUT PAR ACTIONS (EN FCFA) 1 719  1 863  8,4%
DIVIDENDES BRUTS AUX ACTIONNAIRES 57 959 997 930
TAUX DE DISTRIBUTION 57,25%
"""


NSIA_BANK_DIVIDEND_NOTICE_TEXT_SNIPPET = """
NSBC                                   Paiement de dividendes de 759,2612 F CFA par action (IRVM applicable de 12 % pour les personnes physiques et 10 % pour
                                       les personnes morales), le 09/07/2025
"""

ETIT_TEXT_SNIPPET = """
Produit net bancaire 2 089 118  1 268 402  2 063 666  1 251 676  1%  1%
Charges d'exploitation (1 107 756)  (672 571)  (1 112 555)  (674 799)
Resultat brut d'exploitation 981 362  595 831  951 111  576 877
Resultat d'exploitation 657 755  399 354  621 172  376 759
Resultat avant impots 657 829  399 399  581 362  352 614
Resultat net consolide 493 630  299 706  406 923  246 811

Total Actif 27 955 172  17 650 776  27 230 165  16 164 541
Prets et creances sur la clientele 9 906 819  6 255 123  10 542 753  6 258 455
Depots de la clientele 20 423 736  12 895 459  19 973 948  11 857 060
Total capitaux propres 1 794 802  1 133 230  1 734 455  1 029 619
"""


BICC_TEXT_SNIPPET = """
ACTIF-En Millions de FCFA                      31/12/2024    31/12/2025    PASSIF-En Millions de FCFA                     31/12/2024    31/12/2025
CAISSE, BANQUE CENTRALE, CCP                      70 910       126 381    BANQUES CENTRALES, CCP                               0             0
EFFETS PUBLICS ET VALEURS ASSIMILEES             282 803       408 170    DETTES INTERBANCAIRES ET ASSIMILEES             63 032        16 942
CREANCES INTERBANCAIRES ET ASSIMILEES             44 542        26 918    DETTES A L'EGARD DE LA CLIENTELE               819 426       952 872
CREANCES SUR LA CLIENTELE                        564 928      524 439     DETTES REPRESENTEES PAR UN TITRE                     0             0
AUTRES ACTIFS                                      4 207         4 312    EMPRUNTS ET TITRES SUBORDONNES                       0             0
CAPITAUX PROPRES ET RESSOURCES ASSIMILEES        99 783       120 570
TOTAL DE L'ACTIF                               1 015 578    1 126 270

PRODUITS ET CHARGES - En Millions de FCFA                                                              31/12/2024    31/12/2025
PRODUIT NET BANCAIRE                                                                                     68 063        79 563
CHARGES GENERALES D'EXPLOITATION                                                                          34 714        34 248
RESULTAT BRUT D'EXPLOITATION                                                                              30 078        39 122
COUT DU RISQUE                                                                                              1 309         1 498
RESULTAT D'EXPLOITATION                                                                                   28 769        40 620
RESULTAT AVANT IMPOT                                                                                      29 540        41 721
RESULTAT NET                                                                                              26 226        36 520
"""


BICC_DIVIDEND_NOTICE_TEXT_SNIPPET = """
BICI CI                              Paiement de dividendes de 944 F CFA par action (IRVM applicable de 12 % pour les personnes physiques et 10 % pour les
                                     personnes morales), le 23/05/2025
"""

SAFC_TEXT_SNIPPET = """
Postes - Compte de Resultat (en millions de F CFA)
  POSTE      LIBELLES                                                                                                                           31/12/2024       31/12/2023
     1       Produit Net Bancaire                                                                                                                      3 980          3 693                287               8%
     2       Cout du Risque                                                                                                                   -            333 -             447             114               26%
     3       Resultat Net                                                                                                                   -            165 -             579             413               71%

Postes - Actif (en millions de F CFA)
  POSTE      LIBELLES                                                                                                                           31/12/2024       31/12/2023
     1       Operations de tresorerie et operations avec les ets de credit et assimiles                                                                6 767          5 268              1 499               28%
     2       Operations avec la clientele                                                                                                             52 969         50 415              2 554               5%
     3       Operations sur titres et operations diverses                                                                                              4 999          4 899                100               2%
     4       Valeurs Immobilisees                                                                                                                      9 460          9 491 -                  31            0%
     5       Total Actif                                                                                                                              74 195         70 073              4 122               6%

Postes - Passif (en millions de F CFA)
  POSTE      LIBELLES                                                                                                                           31/12/2024       31/12/2023
     1       Operations de tresorerie et operations avec les ets de credit et assimiles                                                               24 662       23 690                  972               4%
     2       Operations avec la clientele                                                                                                              7 821          7 947 -              126               -2%
     3       Operations sur titres et operations diverses                                                                                             36 497         33 056              3 441               10%
     4       Capitaux propres et ressources assimilees                                                                                                 5 215          5 380 -              165               -3%
     5       Total Passif                                                                                                                             74 195         70 073              4 122               6%
"""


STBC_TEXT_SNIPPET = """
SOCIETE IVOIRIENNE DES TABACS (SITAB)
ETATS FINANCIERS INDIVIDUELS SYSCOHADA AU 31 DECEMBRE 2024

BILAN
ACTIF                                                 Exercice 2024              Exercice 2023     PASSIF                                                       Exercice 2024      Exercice 2023
Immobilisations incorporelles                               11 611 209                           9 Capital                                                         4 488 750 000    4 488 750 000
Trésorerie Actif                                        48 201 585 515               7 179 064 203 Report à nouveau                                                  716 836 364    1 784 082 141
Autre actif circulant                                                                              Résultat net de l'exercice                                     44 173 762 491   12 399 004 223
Total Actif                                             94 925 572 191              35 417 065 559 Total Passif                                                   94 925 572 191   35 417 065 559

COMPTE DE RESULTATS
PRODUITS                                              Exercice 2024              Exercice 2023    CHARGES                                                       Exercice 2024     Exercice 2023
Ventes de marchandises                                 213 794 216 965            169 386 596 154 Achats de marchandises et Variation de stocks                  149 838 947 481 144 104 451 075
Valeur ajoutée                                                                                                                                                    60 630 271 566   19 604 848 526
Excédent Brut d'Exploitation                                                                                                                                      57 252 968 172   16 608 969 071
Résultat d'Exploitation                                                                                                                                           57 068 888 519   16 258 209 527
Résultat Activités Ordinaires                                                                                                                                     58 644 061 379   16 800 669 180
Impôts sur le résultat                                                                                                                                             14 466 495 513   4 401 664 957
Bénéfice net                                                                                                                                                      44 173 762 491   12 399 004 223

PROJET D'AFFECTATION DU RESULTAT
Bénéfice net de l'exercice F.CFA                                                                                                                                  44 173 762 491   12 399 004 223
Dividendes aux actionnaires F.CFA                                                                                                                                 35 912 479 084   13 394 943 003
Le dividende brut proposé est de 2000 FCFA par action équivalent à un dividende net de 1805 FCFA
"""


SHEC_TEXT_SNIPPET = """
VIVO ENERGY COTE D'IVOIRE

ACTIF (FCFA)                                                                   PASSIF (FCFA)
                                     Exercice 2024      Exercice 2023                                               Exercice 2024       Exercice 2023
TOTAL ACTIF                    207 064 380 555 168 468 608 785               TOTAL PASSIF                     207 064 380 555 168 468 608 785

Compte de résultat
                                                           Exercice 2024      Exercice 2023       Valeur (FCFA)          Pourcentage (%)
Chiffre d'affaires                          600 707 830 161    550 696 009 519         50 011 820 642           9%
Résultat d'exploitation                      11 336 978 953       8 485 512 286          2 851 466 667          34%
RESULTAT NET                                  5 353 993 378       4 011 602 748          1 342 390 630          33%
"""

SHEC_DIVIDEND_NOTICE_2023_TEXT_SNIPPET = """
Troisieme resolution :
Dotation de dividende                           (b)                -4 012 000 000
Au regard de ce qui precede, nous proposons d'affecter en dividende FCFA 4 012 000 000, soit un
montant de 64 FCFA brut par action (soit 57 FCFA net d'IRVM)
"""

SHEC_DIVIDEND_NOTICE_2024_TEXT_SNIPPET = """
Troisieme resolution :
Dotation de dividende                     (b)        -5 390 000 000
Au regard de ce qui precede, nous proposons l'affectation en dividende de cinq milliards trois cent
quatre-vingt-dix millions de francs CFA, soit un montant de 85.56 FCFA brut par action.
"""

SHEC_DIVIDEND_NOTICE_2023_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/06-06-2024-vivo-energy-ci-avis-de-convocation-assemblee-generale-ordinaire'
SHEC_DIVIDEND_NOTICE_2024_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/27-05-2025-vivo-energy-ci-avis-de-convocation-assemblee-generale-ordinaire'
SHEC_DIVIDEND_NOTICE_TITLE = 'VIVO ENERGY CI : Avis de convocation - Assemblee Generale Ordinaire'


CFAC_TEXT_SNIPPET = """
BILAN
BZ      TOTAL GENERAL                                                                  101 144 577 086       16 131 647 563     85 012 929 523    87 382 395 802
CP      TOTAL CAPITAUX PROPRES ET RESSOURCES ASSIMILEES                                                     19 452 985 667      17 979 153 259

COMPTE DE RESULTAT
XB     CHIFFRE D'AFFAIRES (A + B + C + D)                                                                        158 313 246 307     180 161 567 179
XD     EXCEDENT BRUT D'EXPLOITATION (XC+RK)                                                                        9 373 953 490      12 470 440 569
XE     RESULTAT D'EXPLOITATION (XD+TJ+ RL)                                                                         7 846 693 699      11 108 927 577
XG     RESULTAT DES ACTIVITES ORDINAIRES (XE+XF)                                                                   6 941 869 756      10 332 613 221
XI     RESULTAT NET (XG+XH+RQ+RS)                                                                                  4 693 479 450       6 399 494 092
"""


CFAC_DIVIDEND_NOTICE_TEXT_SNIPPET = """
CFAO MOTORS CI                                                            Paiement de dividendes de 8 F CFA par action (IRVM applicabl ,                       19 08 2025
"""

CIEC_TEXT_SNIPPET = """
ETATS FINANCIERS ANNUELS CONSOLIDES IFRS AU 31 DECEMBRE 2024
BILAN CONSOLIDE AU 31 DECEMBRE 2024 (en millions de francs CFA)
ACTIFS                                                     Note                                         CAPITAUX PROPRES & PASSIFS                                 Note       31 Decembre 2024 31 Decembre 2023
Capital                                                                              14 000          14 000
Reserves consolidees                                                                 15 322          14 581
Resultat de l'exercice                                                               10 526          11 485
Capitaux propres - part Groupe                                                       39 848          40 067
Interets ne conferant pas le controle                                                   189             160
Immobilisations incorporelles                                                         4 946           3 425 Total des capitaux propres                                                           40 037          40 227
Total actif                                                                         563 746         573 935 Total passif et capitaux propres                                                563 746         573 935

COMPTE DE RESULTAT CONSOLIDE AU 31 DECEMBRE 2024 (en millions de francs CFA)
Prestations de service                                                             242 067          235 012
Ventes de marchandises                                                              22 405           20 382
Produits des activites ordinaires                                                  264 472          255 395
Resultat operationnel courant                                                       18 216           16 771
Resultat operationnel                                                               18 200           16 833
Resultat net - Part du groupe                                                       10 526           11 485

PROJET D'AFFECTATION DU RESULTAT DE L'EXERCICE (en millions de francs CFA)
Resultat net de l'exercice (A)                            10 101
Affectation aux dividendes  (C)                           10 080

Nombre d'actions en circulation                                         56 000 000       56 000 000
"""

SDCC_TEXT_SNIPPET = """
BILAN ( en milliers de francs CFA)
Capital                                                    4.500.000       4.500.000
Primes et reseives                                         7.369.735       7.064.218
Résultat de l'exercice                                      4.903.679       4.805.517
Autres capitaux propres                                     2.975.242       2.699.235
Total actif                                               381.717.984     353.554.454

COMPTE DE RESULTAT (en milliers de FCFA)
Chiffre d'affaires                                        175.458.474     160.671.009
Résultat d'exploitation                                      9.389.199       8.148.301
Résultat net                                                4.903.679       4.805.517

PROJET D'AFFECTATION DU RESULTAT DE L'EXERCICE (en francs CFA)

   AFFECTATIONS                                                       MONTANT                   ORIGINES                                               MONTANT

   Dividendes                                                          4.815.000.000            Report à nouveau antérieur                              2.247.215.550

   Report à nouveau                                                    2.335.894.674            Résultat net de l'exercice                              4.903.679.124
"""


PALC_TEXT_SNIPPET = """
TOTAL ACTIF (TOTAL ASSETS)                                                       202 603 319 486   205 938 435 407
TOTAL CAPITAUX PROPRES ET RESSOURCES ASSIMILEES (Equity)                        135 061 151 231   128 875 431 052

COMPTE DE RESULTAT (INCOME STATEMENTS)                                   31-12- 2024        31-12- 2023
CHIFFRE D'AFFAIRES (Sales revenues)                                     172 182 501 626    206 244 390 609
EXCEDENT BRUT D'EXPLOITATION (Ebitda)                                    37 115 861 736     42 575 370 176
RESULTAT D'EXPLOITATION (Operating result)                               19 393 765 433     28 502 238 976
RESULTAT DES ACTIVITES ORDINAIRES                                        21 924 636 759     28 881 438 139
RESULTAT NET (NET RESULT)                                                 15 861 642 995     19 351 845 631

II - PROPOSITION D’AFFECTATION DU RESULTAT
NET RESULT ALLOCATION PROPOSAL REVISED SYSCOHADA

L’Assemblée Générale, approuvant la proposition du Conseil d’Administration, décide de procéder
à une distribution de dividendes pour un montant brut de 7 930 821 498 F CFA, soit 513 F CFA
brut par action et d’inscrire le solde du bénéfice net de l’exercice, soit 7 930 821 498 F CFA en
« Report à nouveau ».
"""


ONTC_TEXT_SNIPPET = """
Donnees Financieres
Le resultat net de ONATEL ressort a 21,5 Milliards de FCFA au 31 decembre 2024.
(En MFCFA)                              2023              2024            2024/2023
Chiffre d'affaires                      139 154           141 841            2%
Resultat d'exploitation                  33 312            33 565            1%
Resultat Financier                        -3 042            -2 958           3%
Resultat Net                             21 129            21 471            2%

Synthese des masses du bilan au 31 decembre 2024
Actif                        2023        2024        Variation (%)   Passif                         2023      2024       Variation (%)
Actif Immobilise            185 463     196 302           6%         Ressources stables            128 914   129 788         1%
Actif Circulant              46 575      53 650          15%         Passif Circulant              108 665   126 229         16%
Tresorerie - Actif           55 960      51 534           -8%        Tresorerie - Passif            50 410    45 477        -10%
Total actif                 288 000     301 493           5%         Total passif                  288 000   301 493         5%

Capital                                                                  34 000    34 000       0%
Primes , Reserves                                                         6 800     6 800       0%
Resultat net de l'exercice (benefice + ou perte -)                       21 471    21 129       2%
TOTAL CAPITAUX PROPRES ET RESSOURCES ASSIMILEES                          62 561    61 929       1%
Emprunts et dettes financieres diverses                                  55 560    55 702       0%

3       31 decembre 2024
L’Assemblee Generale, statuant aux conditions de quorum et de majorite requises pour les
Assemblees Generales Ordinaires, constate que l’exercice clos au 31 decembre 2024 degage
un resultat net beneficiaire de 21 471 148 928 FCFA.
La proposition de distribution des dividendes se presente comme suit :
   Affectation aux Dividendes : 14 729 180 800 FCFA
L'Assemblee Generale approuve l’affectation proposee par le Conseil d’Administration et
decide de distribuer un dividende de 14 729 180 800 FCFA a raison de 216, 6056 FCFA pour
chacune des 68 000 000 actions composant le capital social et ayant droit du fait de leur date
de jouissance. Ce dividende sera mis en paiement a partir du 21 juillet 2025.
Le dividende par action net de l’IRCM ressort donc a 189, 5299 FCFA.
"""


ORAC_TEXT_SNIPPET = """
Groupe Orange Côte d’Ivoire              Résultats financiers consolidés au 31 Décembre 2024

                                          Indicateurs
                                          Chiffre d'affaires                                  1 084,1            1 016,5            +6,6%              +67,5
                                          Résultat d'exploitation                              263,2              258,0             +2,0%              +5,2
                                          Résultat net attribuable aux propriétaires de la maison mère                                    112,8              110,5             +2,1%               +2,3

Etats financiers consolidés 2024 IFRS_Actif

                   Total de l’actif                                  2 3 09 ,1   2 074,7    23 4,4      11,3 %

Etats financiers consolidés 2024 IFRS_Passif
             Total capitaux propres                                                                  713 ,8     724,0     (10,2)     (1,4,%)

L’Assemblée Générale, approuvant la proposition du Conseil d’Administration réuni le 19 février 2024, décide de :

  ▪    affecter intégralement le résultat net dudit exercice en dividendes à hauteur de 107 922 811 632 FCFA,

  ▪    portant ainsi le montant total des dividendes bruts au titre de l’exercice clos le 31 décembre 2024 à 112 991 512 500 FCFA.

En conséquence, l’Assemblée Générale fixe à 750 FCFA le dividende brut revenant à chaque action.
"""


TTLC_TEXT_SNIPPET = """
COMPTE DE RESULTAT AU 31/12/2024
(en millions de FCFA)                                         2024                               2023              Var en %
Chiffre d'affaires                                                   621 042                578 922
Autres produits                                                        9 906                 10 655
Chiffre d'affaires & Autres produits                                 630 948                589 577                     7%
Valeur Ajoutee                                                        26 774                  29 550
Excédent brut d'exploitation                                          20 029                  21 611                 -7%
Résultat d'exploitation                                               10 491                  12 087                -13%
Résultat financier                                                    2 687                      -54
Résultat des activités ordinaires                                     13 178                  12 033                 10%
Bénéfice net                                                           9 374                   8 709                  8%

BILAN AU 31/12/2024
ACTIF (en millions de FCFA)                 2024      2023    PASSIF                                        2024        2023
Immobilisations incorporelles              2 425           2 761   Capital, primes et réserves             27 707     32 957
Immobilisations corporelles               60 406          55 467   Résultat net de l'exercice               9 374      8 709
Immobilisations financières                8 209          10 846   Autres capitaux propres                  4 033      4 033
Actif circulant                          106 956          93 726   Capitaux propres                        41 115     45 699
Trésorerie - Actif                        13 531           4 825   Emprunts à LT                            1 681      1 052
Total Actif                              191 526         167 625   Provisions financières pour
                                                                   risques et charges                       1 468      1 383
                                                                   Dettes financières et
                                                                   ressources assimilées                    3 149      2 435
                                                                   Clients, avances reçues                 33 608     26 937
                                                                   Fournisseurs d'exploitation             76 315     69 799
                                                                   Dettes fiscales et sociales
                                                                   et autres dettes                        15 604      6 898
                                                                   Passif circulant                       125 527    103 635
                                                                   Trésorerie - Passif                     21 735     15 856
                                                                   Total Passif                           191 526    167 625

Projet d'affectation :
Dividendes à distribuer 14.000
"""


SPHC_TEXT_SNIPPET = """
Immobilisations corporelles                                             108 024 207 843          101 602 693 927      MARGE COMMERCIALE                                                                0          110 025 973

Actifs circulants HAO                                                                                                 CHIFFRE D'AFFAIRES                                                 340 830 548 704     279 437 727 425

TOTAL ACTIF                                                             225 842 735 644          222 208 164 550      Achats de matières premières et fournitures liées                 -185 052 282 570     -166 266 403 509

Capital social                                                           14 593 620 855           14 593 620 855      Autres achats                                                       -28 832 950 767     -26 300 267 320

Résultat net                                                             24 972 070 150           18 790 217 905      Transports                                                           -5 295 452 879      -4 769 302 228

Autres capitaux propres                                                   8 649 304 155             8 649 304 155     Services extérieurs                                                 -22 139 256 649     -20 625 090 805
CAPITAUX PROPRES ET RESSOURCES ASSIMILEES                               137 936 908 394          122 370 184 084      Impôts et taxes                                                     -15 419 221 902     -13 956 175 123

VALEUR AJOUTEE                                                      82 192 019 929       69 592 011 225
EXCEDENT BRUT D'EXPLOITATION                                        49 671 937 893       40 098 245 829
RESULTAT D'EXPLOITATION                                             38 134 121 165       29 445 590 532
RESULTAT DES ACTIVITES ORDINAIRES                                   34 651 749 910       25 737 576 855
RESULTAT NET                                                        24 972 070 150       18 790 217 905

PROJET D'AFFECTATION DU RESULTAT
ORIGINES                                                         Exercice 2025        Exercice 2024
Résultat net de l'exercice                                          24 972 070 150       18 790 217 905
AFFECTATIONS
Dividendes                                                          12 497 864 445        9 405 345 840
"""


SPHC_DIVIDEND_NOTICE_TEXT_SNIPPET = """
OPERATIONS EN COURS
Emetteur                               Opération

BRVM                                   Paiement de dividendes Paiement de dividendes de 368 F CFA par action (IRVM applicable de 12 % pour les personnes
                                       physiques et 10 % pour les personnes morales), le 17/07/2025

AVIS
Entité         N°                Nature                                    Objet

BRVM           150-2025          Paiement de dividendes                    Paiement de dividendes - Exercice 2024 - SAPH CI
"""


BOA_BRVM24_TEXT_SNIPPET = """
BOA-BENIN Principaux indicateurs financiers
TOTAL BILAN 906 824    940 188
FONDS PROPRES 112 818    117 397
BOA-BENIN Performances commerciales
Depots 646 519    734 344    13,6%    0,7%
Credits 401 276    408 396    1,8%    7,2%
BOA-BENIN Performances financieres (suite)
Produit Net Bancaire 47 832    46 526    -2,7%
Charges generales d'exploitation -25 525    -24 947    -2,3%
Resultat Brut d Exploitation 22 307    21 579    -3,3%
Cout du risque net de reprises 706    -124    -117,6%
Resultat Net 21 529    19 647    -8,7%
BOA-BENIN Principaux indicateurs boursiers
DPA - Dividende brut / action (XOF) 372    493    493
Payout Ratio (1) 70%    102%    102%
DIVIDENDE PROPOSE A L AGO DU 2 AVRIL 2025 DE 19 997 MILLIONS FCFA (493 XOF PAR ACTION), EN HAUSSE DE 33% PAR RAPPORT A 2023
MISE EN PAIEMENT A PARTIR DU 28 MAI 2025
"""


BOA_BRVM24_MULTILINE_TEXT_SNIPPET = """
BOA-COTE D IVOIRE Apercu
Principaux indicateurs financiers
En millions de FCFA

          TOTAL BILAN                PRODUIT NET BANCAIRE
             +14,6%                        +19,6%
                      1.075.479                    72.724
    938.739
                                      60.811
      2023              2024
                                       2023          2024

        FONDS PROPRES                     RESULTAT NET
           +17,6%                            +22,9%
                      112.644                       32.044
     95.801                           26.075
      2023              2024           2023         2024

BOA-COTE D IVOIRE Performances commerciales
Depots
713 574    856 234    20,0%    3,3%
Credits 453 495    432 070    -4,7%    5,0%
BOA-COTE D IVOIRE Performances financieres
Produit Net Bancaire 60 811    72 724    19,6%
Charges generales
-24 969    -26 710    7,0%
d'exploitation
Resultat Brut d Exploitation 35 842    46 014    28,4%
Cout du risque net de reprises -4 824    -6 791    40,8%
Resultat Net 26 075    32 044    22,9%
BOA-COTE D IVOIRE Principaux indicateurs boursiers
DPA - Dividende brut / action (XOF) 380    521    521
Payout Ratio (1) 58,3%    65,0%    65,0%
FPA - Fonds propres / action (XOF) 2 395    2 816    2 816 L'AGO DU 16 AVRIL 2025 A VOTE UN DIVIDENDE DE
var BPA 29,9%    22,9%    n.a 20,8 MILLIARDS FCFA (521 XOF PAR ACTION), EN
var DPA 26,7%    37,1%    n.a HAUSSE DE 37%.
MISE EN PAIEMENT A PARTIR DU 20 MAI 2025
"""


BOA_BRVM24_STAGGERED_TEXT_SNIPPET = """
BOA-NIGER Principaux indicateurs financiers
En millions de FCFA
          TOTAL BILAN            PRODUIT NET BANCAIRE
              -7,9%                      -20,7%
     349.869
                                  26.976
                   322.404                     21.380
       2023           2024         2023         2024

        FONDS PROPRES                 RESULTAT NET
             -7,7%                       -50,4%
      45.669
                   42.156         10.077
                                                5.002
       2023           2024         2023         2024

BOA-NIGER Performances commerciales
Depots 205 153    182 589    -11,0%    -7,1%
Credits 183 084    162 488    -11,2%    -1,3%
BOA-NIGER Performances financieres
Produit Net Bancaire 26 976    21 380    -20,7%
Charges generales d'exploitation -12 988    -13 130    1,1%
Resultat Brut d'Exploitation 13 988    8 251    -41,0%
Cout du risque net de reprises -2 466    -2 716    10,2%
Resultat Net 10 077    5 002    -50,4%
BOA-NIGER Principaux indicateurs boursiers
DPA - Dividende brut / action (XOF) 409    225    225
Payout Ratio (1) 85%    94%    94%
DIVIDENDE PROPOSE A L AGO DU 3 AVRIL 2025 DE 4 680 MILLIONS FCFA (225 XOF PAR ACTION), EN BAISSE DE 45% PAR RAPPORT A 2023
MISE EN PAIEMENT A PARTIR DU 31 MAI 2025
"""


BOA_BRVM_BANK_TEXT_SNIPPET = """
Evolution des credits

 En millions de F CFA   2021           2022        Variation

 BOA BENIN               395.862       387.381          -2,1%

 BOA COTE D’IVOIRE       299.695       383.971          28,1%

 BOA NIGER               206.852       192.785          -6,8%

Evolution des depots

 En millions de F CFA     2021            2022           Variation

 BOA BENIN                  645.872           648.844           0,5%

 BOA COTE D’IVOIRE          547.038           645.297       18,0%

 BOA NIGER                  234.001           245.622           5,0%

Evolution des dotations nettes pour risques et charges

  En millions de F CFA       2021          2022      var 21/22

 BOA BENIN                      611         3.668     -500,0%

 BOA COTE D’IVOIRE               -42        -2.737   6435,1%

 BOA NIGER                   -2.035          -779        -61,7%

Evolution du Resultat Net

 En millions de F CFA               2021              2022        Variation

 BOA BENIN                              16.664           19.143       14,9%

 BOA COTE D’IVOIRE                      16.638           20.069       20,6%

 BOA NIGER                              11.070           15.581       40,7%
"""


def test_normalize_alias_value_removes_accents_and_punctuation() -> None:
    assert normalize_alias_value("BOA Cote d'Ivoire") == 'BOA COTE D IVOIRE'
    assert normalize_alias_value('Societe Generale CI') == 'SOCIETE GENERALE CI'


def test_build_company_alias_records_deduplicates_on_normalized_value() -> None:
    records = build_company_alias_records(
        'SGBC',
        'Societe Generale CI',
        'brvm.org',
        extra_aliases=('SGBCI', 'Societe Generale Cote d Ivoire', 'SGBCI'),
    )

    alias_values = {record.alias_value for record in records}
    normalized_values = {record.normalized_value for record in records}

    assert 'SGBC' in alias_values
    assert 'SGBCI' in alias_values
    assert 'Societe Generale Cote d Ivoire' in alias_values
    assert 'SOCIETE GENERALE COTE D IVOIRE' in normalized_values


def test_company_source_profile_uses_ontbf_richbourse_symbol() -> None:
    assert get_company_source_profile("ONTC").richbourse_symbol == "ONTBF"


def test_shell_alias_overrides_cover_vivo_energy_ci() -> None:
    aliases = COMPANY_ALIAS_OVERRIDES["SHEC"]

    assert "Vivo Energy CI" in aliases
    assert normalize_alias_value("Vivo Energy Cote d Ivoire") in {
        normalize_alias_value(alias) for alias in aliases
    }


def test_build_sonatel_reference_records_extracts_periods_lines_and_dividends() -> None:
    periods, lines, dividends = build_sonatel_reference_records(
        SONATEL_TEXT_SNIPPET,
        publication_date=date(2025, 4, 16),
    )

    assert len(periods) == 3
    assert len(lines) == 12
    assert len(dividends) == 11

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 4, 16)

    revenue_2024 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2024)
    assert str(revenue_2024.amount) == '1776443'

    dividend_2024 = next(item for item in dividends if item.fiscal_year == 2024)
    assert str(dividend_2024.dividend_per_share) == '1655'
    assert dividend_2024.payout_ratio == 0.76


def test_build_sib_reference_records_extracts_periods_lines_and_dividend() -> None:
    periods, lines, dividends = build_sib_reference_records(
        SIB_TEXT_SNIPPET,
        publication_date=date(2025, 5, 16),
    )

    assert len(periods) == 2
    assert len(lines) == 22
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2023
    assert periods[-1].publication_date == date(2025, 5, 16)
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'SIBC',
        'comparative_value': False,
        'statement_unit': 'billion_xof',
    }

    total_assets_2023 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2023)
    assert str(total_assets_2023.amount) == '1606'

    pnb_2023 = next(item for item in lines if item.line_code == 'net_banking_income' and item.fiscal_year == 2023)
    assert str(pnb_2023.amount) == '95.6'

    cost_of_risk_2022 = next(item for item in lines if item.line_code == 'cost_of_risk' and item.fiscal_year == 2022)
    assert str(cost_of_risk_2022.amount) == '-2.3'

    dividend_2023 = dividends[0]
    assert str(dividend_2023.dividend_per_share) == '550'
    assert str(dividend_2023.gross_amount_total) == '27500000000'
    assert dividend_2023.payout_ratio == 0.63



def test_build_nsia_banque_reference_records_extracts_periods_and_lines() -> None:
    periods, lines, dividends = build_nsia_banque_reference_records(
        NSIA_BANK_TEXT_SNIPPET,
        publication_date=date(2025, 3, 25),
    )

    assert len(periods) == 2
    assert len(lines) == 22
    assert dividends == []

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 3, 25)
    assert periods[-1].accounting_standard == 'OHADA'

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '2514388'

    deposits_2024 = next(item for item in lines if item.line_code == 'customer_deposits' and item.fiscal_year == 2024)
    assert str(deposits_2024.amount) == '1700893'

    cost_of_risk_2023 = next(item for item in lines if item.line_code == 'cost_of_risk' and item.fiscal_year == 2023)
    assert str(cost_of_risk_2023.amount) == '-3376'

    net_income_2024 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2024)
    assert str(net_income_2024.amount) == '38112'


def test_build_nsia_banque_reference_records_extracts_dividend_notice() -> None:
    periods, lines, dividends = build_nsia_banque_reference_records(
        NSIA_BANK_TEXT_SNIPPET,
        publication_date=date(2025, 3, 25),
        dividend_notice_text=NSIA_BANK_DIVIDEND_NOTICE_TEXT_SNIPPET,
    )

    assert len(periods) == 2
    assert len(lines) == 22
    assert len(dividends) == 1

    dividend_2024 = dividends[0]
    assert str(dividend_2024.dividend_per_share) == '759.2612'
    assert dividend_2024.payment_date == date(2025, 7, 9)
    assert dividend_2024.notes == 'BRVM notice states 759,2612 F CFA per action.'


def test_build_sgbc_reference_records_extracts_periods_lines_and_dividend() -> None:
    periods, lines, dividends = build_sgbc_reference_records(
        SGBC_TEXT_SNIPPET,
        publication_date=date(2025, 2, 7),
    )

    assert len(periods) == 2
    assert len(lines) == 22
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 2, 7)
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'SGBC',
        'comparative_value': False,
        'statement_unit': 'million_xof',
        'extraction_scope': 'secondary_annual_report',
    }

    pnb_2024 = next(item for item in lines if item.line_code == 'net_banking_income' and item.fiscal_year == 2024)
    assert str(pnb_2024.amount) == '263207'

    cost_of_risk_2024 = next(item for item in lines if item.line_code == 'cost_of_risk' and item.fiscal_year == 2024)
    assert str(cost_of_risk_2024.amount) == '-36235'

    total_assets_2023 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2023)
    assert str(total_assets_2023.amount) == '3437669'

    dividend_2024 = dividends[0]
    assert str(dividend_2024.dividend_per_share) == '1863'
    assert str(dividend_2024.gross_amount_total) == '57959997930'
    assert dividend_2024.payout_ratio == 0.5725


def test_build_etit_reference_records_extracts_periods_and_lines() -> None:
    periods, lines, dividends = build_etit_reference_records(
        ETIT_TEXT_SNIPPET,
        publication_date=date(2025, 3, 28),
    )

    assert len(periods) == 2
    assert len(lines) == 20
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 3, 28)
    assert periods[-1].accounting_standard == 'IFRS'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'ETIT',
        'comparative_value': False,
        'statement_unit': 'million_xof',
        'extraction_scope': 'secondary_summary_report',
    }

    operating_expenses_2024 = next(item for item in lines if item.line_code == 'operating_expenses' and item.fiscal_year == 2024)
    assert str(operating_expenses_2024.amount) == '-672571'

    total_assets_2023 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2023)
    assert str(total_assets_2023.amount) == '16164541'

    equity_2024 = next(item for item in lines if item.line_code == 'equity' and item.fiscal_year == 2024)
    assert str(equity_2024.amount) == '1133230'

    net_income_2024 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2024)
    assert str(net_income_2024.amount) == '299706'

    dividend_2024 = dividends[0]
    assert str(dividend_2024.dividend_per_share) == '0'
    assert str(dividend_2024.gross_amount_total) == '0'
    assert dividend_2024.payout_ratio == 0.0
    assert dividend_2024.quality_flag == 'no_dividend_reported'
    assert dividend_2024.source_document_date == date(2025, 3, 28)


def test_build_bicc_reference_records_extracts_periods_and_lines() -> None:
    periods, lines, dividends = build_bicc_reference_records(
        BICC_TEXT_SNIPPET,
        publication_date=date(2026, 4, 17),
    )

    assert len(periods) == 2
    assert len(lines) == 22
    assert dividends == []

    assert periods[-1].fiscal_year == 2025
    assert periods[-1].publication_date == date(2026, 4, 17)
    assert periods[-1].accounting_standard == 'OHADA'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'BICC',
        'comparative_value': False,
        'statement_unit': 'million_xof',
        'extraction_scope': 'secondary_financial_report',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '1015578'

    deposits_2025 = next(item for item in lines if item.line_code == 'customer_deposits' and item.fiscal_year == 2025)
    assert str(deposits_2025.amount) == '952872'

    operating_income_2025 = next(item for item in lines if item.line_code == 'operating_income' and item.fiscal_year == 2025)
    assert str(operating_income_2025.amount) == '40620'

    net_income_2025 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2025)
    assert str(net_income_2025.amount) == '36520'


def test_build_bicc_reference_records_extracts_dividend_notice() -> None:
    periods, lines, dividends = build_bicc_reference_records(
        BICC_TEXT_SNIPPET,
        publication_date=date(2026, 4, 17),
        dividend_notice_text=BICC_DIVIDEND_NOTICE_TEXT_SNIPPET,
    )

    assert len(periods) == 2
    assert len(lines) == 22
    assert len(dividends) == 1

    dividend_2024 = dividends[0]
    assert str(dividend_2024.dividend_per_share) == '944'
    assert dividend_2024.payment_date == date(2025, 5, 23)
    assert dividend_2024.notes == 'BRVM notice states 944 F CFA per action.'


def test_build_safc_reference_records_extracts_periods_and_lines() -> None:
    periods, lines, dividends = build_safc_reference_records(
        SAFC_TEXT_SNIPPET,
        publication_date=date(2025, 7, 3),
    )

    assert len(periods) == 2
    assert len(lines) == 14
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 7, 3)
    assert periods[-1].accounting_standard == 'OHADA'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'SAFC',
        'comparative_value': False,
        'statement_unit': 'million_xof',
        'extraction_scope': 'secondary_year_end_activity_report',
        'reporting_entity': 'Alios Finance Cote d Ivoire',
    }

    total_assets_2023 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2023)
    assert str(total_assets_2023.amount) == '70073'

    customer_loans_2024 = next(item for item in lines if item.line_code == 'customer_loans' and item.fiscal_year == 2024)
    assert str(customer_loans_2024.amount) == '52969'

    customer_deposits_2024 = next(item for item in lines if item.line_code == 'customer_deposits' and item.fiscal_year == 2024)
    assert str(customer_deposits_2024.amount) == '7821'

    equity_2024 = next(item for item in lines if item.line_code == 'equity' and item.fiscal_year == 2024)
    assert str(equity_2024.amount) == '5215'

    cost_of_risk_2023 = next(item for item in lines if item.line_code == 'cost_of_risk' and item.fiscal_year == 2023)
    assert str(cost_of_risk_2023.amount) == '-447'

    net_income_2024 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2024)
    assert str(net_income_2024.amount) == '-165'

    dividend_2024 = dividends[0]
    assert str(dividend_2024.dividend_per_share) == '0'
    assert str(dividend_2024.gross_amount_total) == '0'
    assert dividend_2024.payout_ratio == 0.0
    assert dividend_2024.quality_flag == 'no_dividend_inferred'
    assert dividend_2024.source_document_date == date(2025, 7, 3)


def test_build_stbc_reference_records_extracts_periods_lines_and_dividend() -> None:
    periods, lines, dividends = build_stbc_reference_records(
        STBC_TEXT_SNIPPET,
        publication_date=date(2025, 7, 7),
    )

    assert len(periods) == 2
    assert len(lines) == 12
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 7, 7)
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'STBC',
        'comparative_value': False,
        'statement_unit': 'xof',
        'extraction_scope': 'secondary_financial_report',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '94925572191'

    revenue_2023 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2023)
    assert str(revenue_2023.amount) == '169386596154'

    pre_tax_income_2024 = next(item for item in lines if item.line_code == 'pre_tax_income' and item.fiscal_year == 2024)
    assert str(pre_tax_income_2024.amount) == '58644061379'

    net_income_2024 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2024)
    assert str(net_income_2024.amount) == '44173762491'

    dividend_2024 = dividends[0]
    assert str(dividend_2024.dividend_per_share) == '2000'
    assert str(dividend_2024.gross_amount_total) == '35912479084'
    assert dividend_2024.payout_ratio is None


def test_build_shec_reference_records_extracts_periods_and_lines() -> None:
    periods, lines, dividends = build_shec_reference_records(
        SHEC_TEXT_SNIPPET,
        publication_date=date(2025, 5, 16),
        dividend_notice_texts={
            2023: SHEC_DIVIDEND_NOTICE_2023_TEXT_SNIPPET,
            2024: SHEC_DIVIDEND_NOTICE_2024_TEXT_SNIPPET,
        },
        dividend_notice_titles={
            2023: SHEC_DIVIDEND_NOTICE_TITLE,
            2024: SHEC_DIVIDEND_NOTICE_TITLE,
        },
        dividend_notice_urls={
            2023: SHEC_DIVIDEND_NOTICE_2023_URL,
            2024: SHEC_DIVIDEND_NOTICE_2024_URL,
        },
        dividend_notice_dates={
            2023: date(2024, 6, 6),
            2024: date(2025, 5, 27),
        },
    )

    assert len(periods) == 2
    assert len(lines) == 8
    assert len(dividends) == 2

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 5, 16)
    assert periods[-1].accounting_standard == 'OHADA'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'SHEC',
        'comparative_value': False,
        'statement_unit': 'xof',
        'extraction_scope': 'secondary_financial_report',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '207064380555'

    revenue_2023 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2023)
    assert str(revenue_2023.amount) == '550696009519'

    operating_income_2024 = next(item for item in lines if item.line_code == 'operating_income' and item.fiscal_year == 2024)
    assert str(operating_income_2024.amount) == '11336978953'

    net_income_2024 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2024)
    assert str(net_income_2024.amount) == '5353993378'

    dividend_2023 = next(item for item in dividends if item.fiscal_year == 2023)
    assert str(dividend_2023.dividend_per_share) == '64'
    assert str(dividend_2023.gross_amount_total) == '4012000000'
    assert dividend_2023.source_document_url == SHEC_DIVIDEND_NOTICE_2023_URL
    assert dividend_2023.source_document_title == SHEC_DIVIDEND_NOTICE_TITLE
    assert dividend_2023.source_document_date == date(2024, 6, 6)
    assert abs(dividend_2023.payout_ratio - float(Decimal('4012000000') / Decimal('4011602748'))) < 1e-12

    dividend_2024 = next(item for item in dividends if item.fiscal_year == 2024)
    assert str(dividend_2024.dividend_per_share) == '85.56'
    assert str(dividend_2024.gross_amount_total) == '5390000000'
    assert dividend_2024.source_document_url == SHEC_DIVIDEND_NOTICE_2024_URL
    assert dividend_2024.source_document_title == SHEC_DIVIDEND_NOTICE_TITLE
    assert dividend_2024.source_document_date == date(2025, 5, 27)
    assert abs(dividend_2024.payout_ratio - float(Decimal('5390000000') / Decimal('5353993378'))) < 1e-12


def test_build_cfac_reference_records_extracts_periods_and_lines() -> None:
    periods, lines, dividends = build_cfac_reference_records(
        CFAC_TEXT_SNIPPET,
        publication_date=date(2025, 5, 16),
    )

    assert len(periods) == 2
    assert len(lines) == 14
    assert dividends == []

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 5, 16)
    assert periods[-1].accounting_standard == 'OHADA'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'CFAC',
        'comparative_value': False,
        'statement_unit': 'xof',
        'extraction_scope': 'secondary_financial_report',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '85012929523'

    equity_2023 = next(item for item in lines if item.line_code == 'equity' and item.fiscal_year == 2023)
    assert str(equity_2023.amount) == '17979153259'

    revenue_2024 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2024)
    assert str(revenue_2024.amount) == '158313246307'

    pre_tax_income_2024 = next(item for item in lines if item.line_code == 'pre_tax_income' and item.fiscal_year == 2024)
    assert str(pre_tax_income_2024.amount) == '6941869756'

    net_income_2023 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2023)
    assert str(net_income_2023.amount) == '6399494092'


def test_build_cfac_reference_records_extracts_dividend_notice() -> None:
    periods, lines, dividends = build_cfac_reference_records(
        CFAC_TEXT_SNIPPET,
        publication_date=date(2025, 5, 16),
        dividend_notice_text=CFAC_DIVIDEND_NOTICE_TEXT_SNIPPET,
    )

    assert len(periods) == 2
    assert len(lines) == 14
    assert len(dividends) == 1

    dividend_2024 = dividends[0]
    assert str(dividend_2024.dividend_per_share) == '8'
    assert dividend_2024.payment_date == date(2025, 8, 19)
    assert dividend_2024.notes == 'BRVM notice states 8 F CFA per action.'


def test_build_ciec_reference_records_extracts_periods_lines_and_dividend() -> None:
    periods, lines, dividends = build_ciec_reference_records(
        CIEC_TEXT_SNIPPET,
        publication_date=date(2025, 4, 30),
    )

    assert len(periods) == 2
    assert len(lines) == 10
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 4, 30)
    assert periods[-1].accounting_standard == 'IFRS'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'CIEC',
        'comparative_value': False,
        'statement_unit': 'million_xof',
        'extraction_scope': 'secondary_consolidated_ifrs_section',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '563746'

    equity_2023 = next(item for item in lines if item.line_code == 'equity' and item.fiscal_year == 2023)
    assert str(equity_2023.amount) == '40227'

    revenue_2024 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2024)
    assert str(revenue_2024.amount) == '264472'

    operating_income_2024 = next(item for item in lines if item.line_code == 'operating_income' and item.fiscal_year == 2024)
    assert str(operating_income_2024.amount) == '18200'

    net_income_2023 = next(item for item in lines if item.line_code == 'net_income_parent' and item.fiscal_year == 2023)
    assert str(net_income_2023.amount) == '11485'

    dividend_2024 = dividends[0]
    assert str(dividend_2024.dividend_per_share) == '180.0000'
    assert str(dividend_2024.gross_amount_total) == '10080000000'
    assert dividend_2024.payout_ratio == float(Decimal('10080') / Decimal('10101'))
    assert dividend_2024.quality_flag == 'derived_from_reported_amount'
    assert dividend_2024.notes == 'Dividend per share derived from the approved distribution amount and 56,000,000 shares outstanding disclosed in the 2024 report.'


def test_build_sdcc_reference_records_extracts_periods_lines_and_dividend() -> None:
    periods, lines, dividends = build_sdcc_reference_records(
        SDCC_TEXT_SNIPPET,
        publication_date=date(2024, 4, 30),
    )

    assert len(periods) == 2
    assert len(lines) == 10
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2023
    assert periods[-1].publication_date == date(2024, 4, 30)
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'SDCC',
        'comparative_value': False,
        'statement_unit': 'thousand_xof',
        'extraction_scope': 'syscohada_summary_from_report',
    }

    total_assets_2023 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2023)
    assert str(total_assets_2023.amount) == '381717984'

    equity_2023 = next(item for item in lines if item.line_code == 'equity' and item.fiscal_year == 2023)
    assert str(equity_2023.amount) == '19748656'

    revenue_2023 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2023)
    assert str(revenue_2023.amount) == '175458474'

    dividend_2023 = dividends[0]
    assert str(dividend_2023.dividend_per_share) == '1070'
    assert str(dividend_2023.gross_amount_total) == '4815000000'
    assert dividend_2023.payout_ratio == 0.9819157979636189
    assert dividend_2023.declaration_date == date(2024, 8, 12)


def test_build_palc_reference_records_extracts_periods_and_lines() -> None:
    periods, lines, dividends = build_palc_reference_records(
        PALC_TEXT_SNIPPET,
        publication_date=date(2025, 6, 12),
    )

    assert len(periods) == 2
    assert len(lines) == 14
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 6, 12)
    assert periods[-1].accounting_standard == 'OHADA'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'PALC',
        'comparative_value': False,
        'statement_unit': 'xof',
        'extraction_scope': 'official_annual_report',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '202603319486'

    equity_2023 = next(item for item in lines if item.line_code == 'equity' and item.fiscal_year == 2023)
    assert str(equity_2023.amount) == '128875431052'

    revenue_2024 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2024)
    assert str(revenue_2024.amount) == '172182501626'

    pre_tax_income_2024 = next(item for item in lines if item.line_code == 'pre_tax_income' and item.fiscal_year == 2024)
    assert str(pre_tax_income_2024.amount) == '21924636759'

    net_income_2023 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2023)
    assert str(net_income_2023.amount) == '19351845631'

    dividend_2024 = dividends[0]
    assert str(dividend_2024.dividend_per_share) == '513'
    assert str(dividend_2024.gross_amount_total) == '7930821498'
    assert dividend_2024.source_domain == 'emitteurs'
    assert dividend_2024.quality_flag == 'reported'
    assert abs(dividend_2024.payout_ratio - 0.5) < 1e-9


def test_build_ontc_reference_records_extracts_periods_lines_and_dividend() -> None:
    periods, lines, dividends = build_ontc_reference_records(
        ONTC_TEXT_SNIPPET,
        publication_date=date(2025, 7, 18),
    )

    assert len(periods) == 2
    assert len(lines) == 10
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 7, 18)
    assert periods[-1].accounting_standard == 'OHADA'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'ONTC',
        'comparative_value': False,
        'statement_unit': 'million_xof',
        'extraction_scope': 'secondary_annual_report',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '301493'

    equity_2023 = next(item for item in lines if item.line_code == 'equity' and item.fiscal_year == 2023)
    assert str(equity_2023.amount) == '61929'

    revenue_2024 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2024)
    assert str(revenue_2024.amount) == '141841'

    operating_income_2024 = next(item for item in lines if item.line_code == 'operating_income' and item.fiscal_year == 2024)
    assert str(operating_income_2024.amount) == '33565'

    net_income_2023 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2023)
    assert str(net_income_2023.amount) == '21129'

    dividend_2024 = dividends[0]
    assert str(dividend_2024.dividend_per_share) == '216.6056'
    assert str(dividend_2024.gross_amount_total) == '14729180800'
    assert dividend_2024.payment_date == date(2025, 7, 21)
    assert dividend_2024.payout_ratio == float(Decimal('14729180800') / Decimal('21471148928'))
    assert dividend_2024.notes == 'Gross dividend per share extracted from the AGM resolutions. Net IRCM equivalent: 189.5299 FCFA.'



def test_build_orac_reference_records_extracts_periods_lines_and_dividend() -> None:
    periods, lines, dividends = build_orac_reference_records(
        ORAC_TEXT_SNIPPET,
        publication_date=date(2025, 2, 21),
    )

    assert len(periods) == 2
    assert len(lines) == 10
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 2, 21)
    assert periods[-1].accounting_standard == 'IFRS'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'ORAC',
        'comparative_value': False,
        'statement_unit': 'billion_xof',
        'extraction_scope': 'secondary_consolidated_ifrs_results_presentation',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert total_assets_2024.amount == Decimal('2309.1')

    equity_2023 = next(item for item in lines if item.line_code == 'equity' and item.fiscal_year == 2023)
    assert equity_2023.amount == Decimal('724.0')

    revenue_2024 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2024)
    assert revenue_2024.amount == Decimal('1084.1')

    operating_income_2024 = next(item for item in lines if item.line_code == 'operating_income' and item.fiscal_year == 2024)
    assert operating_income_2024.amount == Decimal('263.2')

    net_income_2023 = next(item for item in lines if item.line_code == 'net_income_parent' and item.fiscal_year == 2023)
    assert net_income_2023.amount == Decimal('110.5')

    dividend_2024 = dividends[0]
    assert dividend_2024.dividend_per_share == Decimal('750')
    assert dividend_2024.gross_amount_total == Decimal('112991512500')
    assert dividend_2024.payout_ratio == float(Decimal('112991512500') / Decimal('107922811632'))
    assert dividend_2024.notes == 'Dividend resolution extracted from the 2024 Orange CI consolidated results presentation.'


def test_build_ttlc_reference_records_extracts_periods_lines_and_dividend() -> None:
    periods, lines, dividends = build_ttlc_reference_records(
        TTLC_TEXT_SNIPPET,
        publication_date=date(2025, 4, 29),
    )

    assert len(periods) == 2
    assert len(lines) == 34
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 4, 29)
    assert periods[-1].accounting_standard == 'OHADA'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'TTLC',
        'comparative_value': False,
        'statement_unit': 'million_xof',
        'extraction_scope': 'official_provisional_financial_report',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '191526'

    equity_2024 = next(item for item in lines if item.line_code == 'equity' and item.fiscal_year == 2024)
    assert str(equity_2024.amount) == '41115'

    revenue_2024 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2024)
    assert str(revenue_2024.amount) == '621042'

    operating_income_2024 = next(item for item in lines if item.line_code == 'operating_income' and item.fiscal_year == 2024)
    assert str(operating_income_2024.amount) == '10491'

    net_income_2024 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2024)
    assert str(net_income_2024.amount) == '9374'

    dividend_2024 = dividends[0]
    assert dividend_2024.quality_flag == 'estimated_from_proposed_amount'
    assert dividend_2024.gross_amount_total == Decimal('14000000000')
    assert dividend_2024.dividend_per_share == (Decimal('14000000000') / Decimal('3148080')).quantize(Decimal('0.0001'))
    assert dividend_2024.payout_ratio == float(Decimal('14000') / Decimal('9374'))
    assert 'proposed distribution amount' in dividend_2024.notes


def test_build_sphc_reference_records_extracts_periods_lines_and_dividend() -> None:
    periods, lines, dividends = build_sphc_reference_records(
        SPHC_TEXT_SNIPPET,
        publication_date=date(2026, 3, 18),
        dividend_notice_text=SPHC_DIVIDEND_NOTICE_TEXT_SNIPPET,
        dividend_notice_date=date(2025, 7, 3),
    )

    assert len(periods) == 2
    assert len(lines) == 14
    assert len(dividends) == 1

    assert periods[-1].fiscal_year == 2025
    assert periods[-1].publication_date == date(2026, 3, 18)
    assert periods[-1].accounting_standard == 'OHADA'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'SPHC',
        'comparative_value': False,
        'statement_unit': 'xof',
        'extraction_scope': 'secondary_financial_report',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert total_assets_2024.amount == Decimal('222208164550')

    equity_2025 = next(item for item in lines if item.line_code == 'equity' and item.fiscal_year == 2025)
    assert equity_2025.amount == Decimal('137936908394')

    revenue_2025 = next(item for item in lines if item.line_code == 'revenue' and item.fiscal_year == 2025)
    assert revenue_2025.amount == Decimal('340830548704')

    pre_tax_income_2024 = next(item for item in lines if item.line_code == 'pre_tax_income' and item.fiscal_year == 2024)
    assert pre_tax_income_2024.amount == Decimal('25737576855')

    net_income_2025 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2025)
    assert net_income_2025.amount == Decimal('24972070150')

    dividend_2024 = dividends[0]
    assert dividend_2024.dividend_per_share == Decimal('368')
    assert dividend_2024.gross_amount_total == Decimal('9405345840')
    assert dividend_2024.payment_date == date(2025, 7, 17)
    assert dividend_2024.payout_ratio == float(Decimal('9405345840') / Decimal('18790217905'))
    assert dividend_2024.notes == 'Gross dividend per share extracted from the BRVM bulletin and cross-checked against the 2025 SAPH CI appropriation table for FY 2024.'


def test_build_boa_brvm_bank_reference_records_extracts_bank_specific_lines() -> None:
    periods, lines, dividends = build_boa_brvm_bank_reference_records(
        BOA_BRVM_BANK_TEXT_SNIPPET,
        company_symbol='BOAC',
        publication_date=date(2023, 4, 3),
    )

    assert len(periods) == 2
    assert len(lines) == 8
    assert dividends == []

    assert periods[-1].fiscal_year == 2022
    assert periods[-1].publication_date == date(2023, 4, 3)
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'BOAC',
        'comparative_value': False,
        'statement_unit': 'million_xof',
        'extraction_scope': 'group_press_release',
    }

    loans_2022 = next(item for item in lines if item.line_code == 'customer_loans' and item.fiscal_year == 2022)
    assert str(loans_2022.amount) == '383971'

    deposits_2021 = next(item for item in lines if item.line_code == 'customer_deposits' and item.fiscal_year == 2021)
    assert str(deposits_2021.amount) == '547038'

    cost_of_risk_2022 = next(item for item in lines if item.line_code == 'cost_of_risk' and item.fiscal_year == 2022)
    assert str(cost_of_risk_2022.amount) == '-2737'

    net_income_2022 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2022)
    assert str(net_income_2022.amount) == '20069'


def test_build_boa_brvm24_reference_records_extracts_periods_lines_and_dividends() -> None:
    periods, lines, dividends = build_boa_brvm24_reference_records(
        BOA_BRVM24_TEXT_SNIPPET,
        company_symbol='BOAB',
        publication_date=date(2025, 5, 14),
    )

    assert len(periods) == 2
    assert len(lines) == 18
    assert len(dividends) == 2

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 5, 14)
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'BOAB',
        'comparative_value': False,
        'statement_unit': 'million_xof',
        'extraction_scope': 'brvm24_investor_presentation',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '940188'

    net_banking_income_2023 = next(item for item in lines if item.line_code == 'net_banking_income' and item.fiscal_year == 2023)
    assert str(net_banking_income_2023.amount) == '47832'

    cost_of_risk_2024 = next(item for item in lines if item.line_code == 'cost_of_risk' and item.fiscal_year == 2024)
    assert str(cost_of_risk_2024.amount) == '-124'

    dividend_2024 = next(item for item in dividends if item.fiscal_year == 2024)
    assert str(dividend_2024.dividend_per_share) == '493'
    assert str(dividend_2024.gross_amount_total) == '19997000000'
    assert dividend_2024.payout_ratio == 1.02
    assert dividend_2024.declaration_date == date(2025, 4, 2)
    assert dividend_2024.payment_date == date(2025, 5, 28)


def test_build_boa_brvm24_reference_records_supports_multiline_rows() -> None:
    periods, lines, dividends = build_boa_brvm24_reference_records(
        BOA_BRVM24_MULTILINE_TEXT_SNIPPET,
        company_symbol='BOAC',
        publication_date=date(2025, 5, 14),
    )

    assert len(periods) == 2
    assert len(lines) == 18
    assert len(dividends) == 2

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '1075479'

    general_expenses_2024 = next(item for item in lines if item.line_code == 'general_expenses' and item.fiscal_year == 2024)
    assert str(general_expenses_2024.amount) == '-26710'

    dividend_2024 = next(item for item in dividends if item.fiscal_year == 2024)
    assert str(dividend_2024.dividend_per_share) == '521'
    assert str(dividend_2024.gross_amount_total) == '20800000000'
    assert dividend_2024.payment_date == date(2025, 5, 20)


def test_build_boa_brvm24_reference_records_supports_staggered_visual_rows() -> None:
    periods, lines, dividends = build_boa_brvm24_reference_records(
        BOA_BRVM24_STAGGERED_TEXT_SNIPPET,
        company_symbol='BOAN',
        publication_date=date(2025, 5, 14),
    )

    assert len(periods) == 2
    assert len(lines) == 18
    assert len(dividends) == 2

    total_assets_2023 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2023)
    assert str(total_assets_2023.amount) == '349869'

    net_income_2024 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2024)
    assert str(net_income_2024.amount) == '5002'

    dividend_2024 = next(item for item in dividends if item.fiscal_year == 2024)
    assert str(dividend_2024.dividend_per_share) == '225'
    assert str(dividend_2024.gross_amount_total) == '4680000000'
    assert dividend_2024.payment_date == date(2025, 5, 31)
